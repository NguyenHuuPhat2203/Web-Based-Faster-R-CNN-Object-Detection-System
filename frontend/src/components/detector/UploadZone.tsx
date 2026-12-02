import React, { useState } from "react";
import { Upload } from "lucide-react";

interface UploadZoneProps {
  inputRef: React.RefObject<HTMLInputElement>;
  onFile: (file: File) => void;
}

/** Click-or-drop target for an MRI image. */
export function UploadZone({ inputRef, onFile }: UploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFile(file);
    e.target.value = ""; // allow re-selecting the same file after Reset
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
    <label
      className={`upload-zone${isDragging ? " dragover" : ""}`}
      onDragOver={dragHandler(true)}
      onDragLeave={dragHandler(false)}
      onDrop={handleDrop}
    >
      <input ref={inputRef} type="file" hidden accept="image/*" onChange={handleFileChange} />
      <Upload size={48} className="mb-4" />
      <p>Drop an MRI image (JPEG or PNG) here</p>
      <p className="text-muted" style={{ fontSize: "0.85rem", marginTop: "0.3rem" }}>
        Supports T1, T2, and FLAIR weighted sequences
      </p>
    </label>
  );
}
