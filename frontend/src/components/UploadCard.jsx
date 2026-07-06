import { useRef, useState } from "react";
import LoadingSpinner from "./LoadingSpinner";

export default function UploadCard({ onFileSelected, previewUrl, onPredict, loading, fileName }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (files) => {
    if (files && files.length > 0 && files[0].type.startsWith("image/")) {
      onFileSelected(files[0]);
    }
  };

  return (
    <div className="glass-card upload-card">
      <div>
        <h3 style={{ margin: "0 0 4px" }}>Upload an image</h3>
        <p style={{ margin: 0, fontSize: 13.5, color: "var(--text-soft)" }}>
          Drag &amp; drop a water-surface photo, or click to browse.
        </p>
      </div>

      <div
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        {previewUrl ? (
          <div className="preview-frame">
            <img src={previewUrl} alt="Preview" />
          </div>
        ) : (
          <>
            <div className="dropzone__icon">📤</div>
            <div>Drop image here or click to select</div>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          accept="image/png, image/jpeg, image/webp, image/bmp"
          style={{ display: "none" }}
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>

      {fileName && (
        <p style={{ margin: 0, fontSize: 12.5, color: "var(--text-soft)" }}>
          Selected: {fileName}
        </p>
      )}

      <button className="btn-primary" onClick={onPredict} disabled={!previewUrl || loading}>
        {loading ? "Analyzing..." : "Run Detection"}
      </button>

      {loading && <LoadingSpinner />}
    </div>
  );
}
