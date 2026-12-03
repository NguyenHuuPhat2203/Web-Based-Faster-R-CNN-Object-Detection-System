import React, { useState } from "react";
import { Upload } from "lucide-react";

/** Click-or-drop target for an MRI slice, filling the stage until a scan is loaded. */
export function UploadZone({ onFile }: { onFile: (file: File) => void }) {
  const [isDragging, setIsDragging] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFile(file);
    e.target.value = ""; // allow re-selecting the same file after a reset
  };

  const dragHandler = (dragging: boolean) => (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(dragging);
  };

  const handleDrop = (e: React.DragEvent) => {
    dragHandler(false)(e);
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith("image/")) onFile(file);
  };

  return (
    <>
      <div className="stage-bar">
        <span className="stage-title muted">No scan loaded</span>
      </div>
      <div className="stage-view">
        <label
          className={`drop-zone reticle${isDragging ? " dragover" : ""}`}
          onDragOver={dragHandler(true)}
          onDragLeave={dragHandler(false)}
          onDrop={handleDrop}
        >
          <input
            className="visually-hidden"
            type="file"
            accept="image/*"
            onChange={handleFileChange}
          />
          <Upload size={28} className="drop-icon" />
          <span className="drop-title">Drop an MRI slice here</span>
          <span className="drop-hint">JPEG or PNG, one slice per file</span>
          <span className="btn btn-primary drop-button">Choose a file</span>
        </label>
      </div>
    </>
  );
}
