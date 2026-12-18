import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";

const MAX_MB = 5;
const TYPES = ["image/jpeg", "image/png", "image/webp"];

export default function Scan() {
  const navigate = useNavigate();
  const fileInput = useRef(null);
  const cameraInput = useRef(null);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  function choose(f) {
    setError("");
    if (!f) return;
    if (!TYPES.includes(f.type)) return setError("Please choose a JPG, PNG or WEBP image.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`Image must be under ${MAX_MB} MB.`);
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function analyse() {
    setBusy(true);
    setError("");
    const form = new FormData();
    form.append("file", file);
    try {
      const result = await api("/predict", { method: "POST", form });
      navigate(`/result/${result.id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold">Scan a leaf</h1>
        <p className="text-stone-600">Tomato, potato or bell pepper. One leaf, close up.</p>
      </div>

      <div
        className="card flex min-h-64 flex-col items-center justify-center gap-4 border-2
          border-dashed border-leaf-500/40 text-center"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => { e.preventDefault(); choose(e.dataTransfer.files[0]); }}
      >
        {preview ? (
          <img src={preview} alt="Selected leaf" className="max-h-72 rounded-xl object-contain" />
        ) : (
          <p className="text-stone-500">Drag a photo here, or use the buttons below</p>
        )}
        <div className="flex flex-wrap justify-center gap-2">
          <button className="btn-ghost" onClick={() => fileInput.current.click()}>
            Choose photo
          </button>
          <button className="btn-ghost" onClick={() => cameraInput.current.click()}>
            Use camera
          </button>
        </div>
        <input ref={fileInput} type="file" accept={TYPES.join(",")} hidden
          onChange={(e) => choose(e.target.files[0])} />
        {/* FR-02: on phones this opens the rear camera directly */}
        <input ref={cameraInput} type="file" accept="image/*" capture="environment" hidden
          onChange={(e) => choose(e.target.files[0])} />
      </div>

      {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700" role="alert">{error}</p>}

      <button className="btn w-full" disabled={!file || busy} onClick={analyse}>
        {busy ? "Analysing… this can take a few seconds" : "Analyse leaf"}
      </button>

      <details className="text-sm text-stone-600">
        <summary className="cursor-pointer">Tips for a good photo</summary>
        <ul className="mt-2 list-disc pl-5">
          <li>Fill most of the frame with one leaf.</li>
          <li>Use daylight; avoid harsh shadows and flash glare.</li>
          <li>Keep the phone steady so the photo is sharp.</li>
          <li>Show the side with the clearest spots (check the underside too).</li>
        </ul>
      </details>
    </div>
  );
}
