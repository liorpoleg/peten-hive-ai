import download from "js-file-download";

// Browser supported text mime types
const textMimeTypes = [
  "text/plain",
  "text/html",
  "text/css",
  "application/javascript",
  "application/json",
  "application/xml",
];

// Browser supported binary mime types
const binaryMimeTypes = [
  "image/webp",
  "image/jpeg",
  "image/png",
  "image/gif",
  "image/svg+xml",
  "audio/mpeg",
  "audio/ogg",
  "video/mp4",
  "video/webm",
  "application/pdf",
];

// All supported mime types
const supportedMimeTypes = [...textMimeTypes, ...binaryMimeTypes];

// Create a URL for the blob, ensuring UTF-8 encoding for text mime types.
const createObjectURL = (content: Blob) => {
  if (textMimeTypes.includes(content.type)) {
    return URL.createObjectURL(
      new Blob([content], { type: `${content.type};charset=UTF-8` }),
    );
  }
  return URL.createObjectURL(content);
};

export const openAttachment = (
  content: Blob,
  name?: string,
  forceDownload = false, // Download the file and not open it in new tab, even if supported.
) => {
  if (!forceDownload && supportedMimeTypes.includes(content.type)) {
    const obj = createObjectURL(content);
    const tab = window.open();
    if (tab) tab.location.href = obj;
    return;
  }

  // Otherwise, download it.
  download(content, name ?? "attachment");
};
