import { confirmedDetections, strongestDetection, type ImageInfo } from "../lib/api/images";
import { displayLabel, isTumor } from "../lib/detections";
import { percent } from "../lib/format";

/** A stored scan on its black well, with the boxes its threshold confirmed drawn over it. */
export function ScanThumb({ image, url }: { image: ImageInfo; url: string | undefined }) {
  const { width, height } = image;
  const boxes = url && width && height ? confirmedDetections(image) : [];
  return (
    <span className="thumb">
      {url && (
        <span className="thumb-media">
          <img src={url} alt="" />
          {boxes.length > 0 && (
            <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
              {boxes.map((d, i) => (
                <rect
                  key={i}
                  x={d.x1}
                  y={d.y1}
                  width={d.x2 - d.x1}
                  height={d.y2 - d.y1}
                  className={isTumor(d.label_name) ? "thumb-box" : "thumb-box negative"}
                />
              ))}
            </svg>
          )}
        </span>
      )}
    </span>
  );
}

/** The scan's strongest confirmed detection as "Tumor 96.5%", or that there is none. */
export function FindingLabel({ image }: { image: ImageInfo }) {
  const top = strongestDetection(image);
  if (!top) {
    return (
      <span className="finding-label">
        <span className="dot" />
        No detection
      </span>
    );
  }
  return (
    <span className="finding-label">
      <span className={isTumor(top.label_name) ? "dot dot-finding" : "dot"} />
      {displayLabel(top.label_name)} <span className="num">{percent(top.score)}</span>
    </span>
  );
}
