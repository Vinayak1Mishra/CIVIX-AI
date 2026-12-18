const MAX_SIDE = 1600; // the server keeps photos at this size too

/**
 * Makes a phone photo small before it is sent: faster on mobile data, and hosts such as Vercel
 * refuse uploads over 4.5 MB. Returns the original when the browser cannot read the photo, so the
 * server can explain what is wrong with it.
 */
export async function shrinkPhoto(file) {
  let picture;
  try {
    picture = await createImageBitmap(file, { imageOrientation: 'from-image' });
  } catch {
    return file;
  }
  const scale = Math.min(1, MAX_SIDE / Math.max(picture.width, picture.height));
  if (scale === 1 && file.size < 1.5 * 1024 * 1024) {
    picture.close();
    return file;
  }
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(picture.width * scale);
  canvas.height = Math.round(picture.height * scale);
  canvas.getContext('2d').drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close();
  const blob = await new Promise((done) => canvas.toBlob(done, 'image/jpeg', 0.9));
  return blob ? new File([blob], file.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' }) : file;
}
