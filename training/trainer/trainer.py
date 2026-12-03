"""Faster R-CNN trainer with TensorBoard logging."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import structlog
import torch
from torch.utils.tensorboard import SummaryWriter

from ml.config import TrainConfig
from ml.core.device import get_device
from ml.models.faster_rcnn import create_faster_rcnn, load_state_dict
from training.trainer.seed import set_seed

logger = structlog.get_logger()

Batch = tuple[list[torch.Tensor], list[dict[str, torch.Tensor]]]


class Batches(Protocol):
    """Detection batches that know their count, e.g. a ``DataLoader`` or a list."""

    def __iter__(self) -> Iterator[Batch]:
        """Yield ``(images, targets)`` batches."""
        ...

    def __len__(self) -> int:
        """Return the number of batches."""
        ...


def _batch_loss(
    model: torch.nn.Module, batch: Batch, device: torch.device
) -> torch.Tensor:
    """Move ``batch`` to ``device`` and return the summed detection losses."""
    images, targets = batch
    images = [image.to(device) for image in images]
    targets = [{k: v.to(device) for k, v in t.items()} for t in targets]
    with torch.amp.autocast("cuda", enabled=device.type == "cuda"):
        return sum(model(images, targets).values())


@torch.inference_mode()
def evaluate_loss(
    model: torch.nn.Module, dataloader: Batches, device: torch.device
) -> float:
    """Return the mean per-image detection loss of ``model`` over ``dataloader``.

    torchvision detection models only return losses in train mode; that is safe
    here because the backbone uses frozen batch norm and the heads have no dropout.
    The previous train/eval mode is restored on exit.

    Raises:
        ValueError: If ``dataloader`` yields no samples.
    """
    was_training = model.training
    model.train()
    total = 0.0
    count = 0
    for batch in dataloader:
        total += float(_batch_loss(model, batch, device)) * len(batch[0])
        count += len(batch[0])
    model.train(was_training)
    if count == 0:
        raise ValueError("evaluation dataloader is empty")
    return total / count


@dataclass
class _Session:
    """Mutable state of one ``fit`` call."""

    model: torch.nn.Module
    optimizer: torch.optim.Optimizer
    scaler: torch.amp.GradScaler
    writer: SummaryWriter
    global_step: int = 0


class FasterRCNNTrainer:
    """Train Faster R-CNN and keep the best checkpoint by validation loss."""

    def __init__(
        self,
        config: TrainConfig,
        output_dir: Path,
        model_factory: Callable[..., torch.nn.Module] = create_faster_rcnn,
    ) -> None:
        """Configure the trainer.

        Args:
            config: Shared train configuration.
            output_dir: Directory for checkpoints and TensorBoard logs.
            model_factory: Called as ``model_factory(num_classes=...)`` to build
                the untrained model.
        """
        self.config = config
        self.output_dir = output_dir
        self.best_path = output_dir / "faster_rcnn_best.pth"
        self._model_factory = model_factory
        self._device = get_device()

    def fit(
        self,
        train_loader: Batches,
        val_loader: Batches,
        resume_from: Path | None = None,
    ) -> Path:
        """Run all epochs and return the path of the best ``.pth`` checkpoint.

        Args:
            train_loader: Training dataloader yielding ``(images, targets)``.
            val_loader: Validation dataloader; its mean loss picks the checkpoint.
            resume_from: Optional ``.pth`` / ``.safetensors`` whose weights
                initialize the model (optimizer state is not restored).

        Raises:
            FileNotFoundError: If ``resume_from`` is given but missing.
        """
        set_seed(self.config.seed, deterministic=False)
        model = self._build_model(resume_from)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        session = _Session(
            model=model,
            optimizer=self._build_optimizer(model),
            scaler=torch.amp.GradScaler("cuda", enabled=self._device.type == "cuda"),
            writer=SummaryWriter(log_dir=str(self.output_dir / "tensorboard")),
        )
        best_val_loss = float("inf")
        try:
            for epoch in range(self.config.epochs):
                train_loss = self._train_epoch(session, train_loader)
                val_loss = evaluate_loss(model, val_loader, self._device)
                logger.info(
                    "epoch_complete",
                    epoch=epoch + 1,
                    train_loss=train_loss,
                    val_loss=val_loss,
                )
                session.writer.add_scalar("train/epoch_loss", train_loss, epoch)
                session.writer.add_scalar("val/epoch_loss", val_loss, epoch)
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    self._save_checkpoint(model, val_loss)
        finally:
            session.writer.close()
        return self.best_path

    def _build_model(self, resume_from: Path | None) -> torch.nn.Module:
        model = self._model_factory(num_classes=self.config.model.num_classes)
        model = model.to(self._device)
        if resume_from is not None:
            if not resume_from.exists():
                raise FileNotFoundError(f"Resume checkpoint: {resume_from}")
            load_state_dict(model, resume_from, device=self._device)
        return model

    def _build_optimizer(self, model: torch.nn.Module) -> torch.optim.Optimizer:
        return torch.optim.SGD(
            [p for p in model.parameters() if p.requires_grad],
            lr=self.config.learning_rate,
            momentum=self.config.momentum,
            weight_decay=self.config.weight_decay,
        )

    def _train_epoch(self, session: _Session, loader: Batches) -> float:
        """Train one epoch; return the mean batch loss."""
        accumulation_steps = self.config.gradient_accumulation_steps
        num_batches = len(loader)
        session.model.train()
        session.optimizer.zero_grad(set_to_none=True)
        running = 0.0
        for step, batch in enumerate(loader):
            # Also step on the last batch so a partial accumulation window is kept.
            update = (step + 1) % accumulation_steps == 0 or step + 1 == num_batches
            running += self._train_step(session, batch, update=update)
        return running / max(num_batches, 1)

    def _train_step(self, session: _Session, batch: Batch, *, update: bool) -> float:
        """Backpropagate one batch; step the optimizer when ``update``."""
        loss = _batch_loss(session.model, batch, self._device)
        accumulation_steps = self.config.gradient_accumulation_steps
        session.scaler.scale(loss / accumulation_steps).backward()
        if update:
            session.scaler.step(session.optimizer)
            session.scaler.update()
            session.optimizer.zero_grad(set_to_none=True)

        value = loss.item()
        session.writer.add_scalar("train/loss", value, session.global_step)
        session.writer.add_scalar(
            "train/lr", session.optimizer.param_groups[0]["lr"], session.global_step
        )
        session.global_step += 1
        return value

    def _save_checkpoint(self, model: torch.nn.Module, val_loss: float) -> None:
        torch.save(model.state_dict(), self.best_path)
        logger.info("checkpoint_saved", path=str(self.best_path), val_loss=val_loss)
