/** Client-side checks only save the student a round trip; the API remains authoritative. */
export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
export const MAX_FILE_NAME_LENGTH = 255;

export function checkFile(file: { name: string; size: number }): string | null {
  if (!file.name.toLowerCase().endsWith(".docx")) {
    return "Choose a Word file ending in .docx. Older .doc files and PDFs are not accepted.";
  }
  if (!file.name.slice(0, -5).trim()) {
    return "The file needs a name before .docx. Rename it and choose it again.";
  }
  if (file.name.length > MAX_FILE_NAME_LENGTH) {
    return `The file name is longer than ${MAX_FILE_NAME_LENGTH} characters. Rename the file and choose it again.`;
  }
  if (file.size === 0) return "This file is empty. Choose your saved Word report.";
  if (file.size > MAX_UPLOAD_BYTES) {
    return `This file is ${formatBytes(file.size)}. The limit is ${formatBytes(MAX_UPLOAD_BYTES)}.`;
  }
  return null;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export async function sha256Hex(data: BufferSource): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}
