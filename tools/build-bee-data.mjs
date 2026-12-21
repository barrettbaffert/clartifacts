#!/usr/bin/env node
/* Encrypt the Bee Prep word data for bee.html.

   The word list and its metadata live OUTSIDE this public repo. This writes
   bee-data.enc = salt(16) | iv(12) | AES-256-GCM ciphertext+tag, with the key
   derived from the passphrase by PBKDF2-SHA256 (200,000 rounds) — the same
   parameters bee.html's decrypt() uses.

     node tools/build-bee-data.mjs <bee.json> <passphrase file>

   bee.json: { words: [{ id, w, alt?, t, k, p, d, s, o, h? }] }  */
import { readFileSync, writeFileSync } from "node:fs";
import { pbkdf2Sync, randomBytes, createCipheriv } from "node:crypto";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const [src, passFile] = process.argv.slice(2);
if (!src || !passFile) { console.error("usage: build-bee-data.mjs <bee.json> <passphrase file>"); process.exit(1); }
const data = JSON.parse(readFileSync(src, "utf8"));
const pass = readFileSync(passFile, "utf8").trim().toLowerCase();
if (pass.length < 8) { console.error("passphrase too short"); process.exit(1); }
const salt = randomBytes(16), iv = randomBytes(12);
const key = pbkdf2Sync(pass, salt, 200000, 32, "sha256");
const c = createCipheriv("aes-256-gcm", key, iv);
const ct = Buffer.concat([c.update(JSON.stringify(data), "utf8"), c.final(), c.getAuthTag()]);
const out = join(dirname(dirname(fileURLToPath(import.meta.url))), "bee-data.enc");
writeFileSync(out, Buffer.concat([salt, iv, ct]));
console.log(`${data.words.length} words -> ${out} (${28 + ct.length} bytes)`);
