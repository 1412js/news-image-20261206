import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_DIMENSION = 1024;
const MAX_BYTES = 1048576;
const PNG_SIGNATURE = [137, 80, 78, 71, 13, 10, 26, 10];
const IHDR_MIN_BYTES = 24;

const here = dirname(fileURLToPath(import.meta.url));
const inputPath = join(here, 'entry.png');

const bytes = readFileSync(inputPath);
const byteLength = bytes.byteLength;

if (byteLength < IHDR_MIN_BYTES) {
  throw new Error(
    `entry.png is too short: ${byteLength} bytes, need at least ${IHDR_MIN_BYTES} to read the IHDR header.`,
  );
}

for (let i = 0; i < PNG_SIGNATURE.length; i++) {
  if (bytes[i] !== PNG_SIGNATURE[i]) {
    throw new Error(
      `entry.png is not a PNG: byte ${i} is ${bytes[i]}, expected ${PNG_SIGNATURE[i]} (PNG signature 89 50 4E 47 0D 0A 1A 0A).`,
    );
  }
}

const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);

if (width === 0 || height === 0) {
  throw new Error(`entry.png has invalid dimensions: ${width}x${height}.`);
}

if (width > MAX_DIMENSION || height > MAX_DIMENSION) {
  throw new Error(
    `entry.png is ${width}x${height}, which exceeds the ${MAX_DIMENSION}x${MAX_DIMENSION} limit.`,
  );
}

if (byteLength > MAX_BYTES) {
  throw new Error(
    `entry.png is ${byteLength} bytes, which exceeds the ${MAX_BYTES}-byte limit.`,
  );
}

const outDir = process.env.MAKEFUN_OUTPUT_DIR || '/output';
mkdirSync(outDir, { recursive: true });

const outputPath = join(outDir, 'entry.png');
writeFileSync(outputPath, bytes);

console.log(
  `entry.png: ${width}x${height}, ${byteLength} bytes -> ${outputPath}`,
);
