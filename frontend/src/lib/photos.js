/** Newest photo of a kind: a place cleaned twice has two after-cleaning photos. */
export const latestPhoto = (complaint, kind) =>
  (complaint?.images || []).filter((i) => i.image_type === kind).sort((a, b) => (a.created_at < b.created_at ? 1 : -1))[0];

export const hasRealAi = (complaint) => complaint?.ai_analysis?.model_mode === 'real';

// Vercel accepts request bodies up to 4.5 MB, and a phone photo is often 5-10 MB. A big photo is
// shrunk in the browser first, to the size the server would shrink it to anyway (1600 px, JPEG).
// Photos that already fit are sent untouched.
const SAFE_UPLOAD_BYTES = 3.5 * 1024 * 1024;
const MAX_SIDE = 1600;

const loadImage = (file) => new Promise((resolve, reject) => {
  const url = URL.createObjectURL(file);
  const img = new Image();
  img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
  img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('unreadable')); };
  img.src = url;
});

const toJpeg = (canvas, quality) => new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality));

export async function prepareUpload(file) {
  if (!file || file.size <= SAFE_UPLOAD_BYTES || !/^image\/(jpeg|png|webp)$/.test(file.type)) return file;
  try {
    const img = await loadImage(file);
    const scale = Math.min(1, MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
    canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
    let blob = null;
    for (const quality of [0.88, 0.75, 0.6]) {
      blob = await toJpeg(canvas, quality);
      if (blob && blob.size <= SAFE_UPLOAD_BYTES) break;
    }
    if (!blob || blob.size >= file.size) return file;
    return new File([blob], `${file.name.replace(/\.[^.]+$/, '') || 'photo'}.jpg`, { type: 'image/jpeg' });
  } catch {
    return file; // the server decides whether the file is usable
  }
}
