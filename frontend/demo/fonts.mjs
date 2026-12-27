// Polices des images du README (licence OFL), téléchargées une fois dans .cache/fonts à une version fixe
// et vérifiée : Roboto, celle de Home Assistant, pour l'interface ; Inter pour les textes de l'en-tête et des
// boutons, convertis en tracés (scripts/readme_header/outlines.py). Aucune n'est versionnée ni jointe aux images.

import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const CACHE = fileURLToPath(new URL("../.cache/fonts", import.meta.url));
const FONTS = {
  roboto: {
    source: "1c627bfa375fc51cf86fabeca4f6e08a95f0aa5c/ofl/roboto/Roboto%5Bwdth%2Cwght%5D.ttf",
    sha256: "d7598e12c5dbef095ff8272cfc55da0250bd07fbdecbac8a530b9b277872a134",
  },
  inter: {
    source: "dbfdcd6cf817c18d0ea706577a40d9c490f2d821/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
    sha256: "29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031",
  },
};
const digest = (bytes) => createHash("sha256").update(bytes).digest("hex");

/** Contenu d'une police ; laissée dans .cache/fonts/<nom>.ttf. */
export async function font(name) {
  const { source, sha256 } = FONTS[name];
  const path = join(CACHE, `${name}.ttf`);
  const cached = await readFile(path).catch(() => null);
  if (cached && digest(cached) === sha256) return cached;
  const response = await fetch(`https://raw.githubusercontent.com/google/fonts/${source}`);
  if (!response.ok) throw new Error(`police ${name} : HTTP ${response.status}`);
  const bytes = Buffer.from(await response.arrayBuffer());
  if (digest(bytes) !== sha256) throw new Error(`police ${name} : contenu inattendu`);
  await mkdir(CACHE, { recursive: true });
  await writeFile(path, bytes);
  return bytes;
}

/** Donne à la page de la démo la police de Home Assistant, sans dépendre de celles de l'ordinateur. */
export async function useRoboto(page) {
  const roboto = (await font("roboto")).toString("base64");
  await page.addStyleTag({ content: `@font-face{font-family:Roboto;font-weight:100 900;src:url(data:font/ttf;base64,${roboto}) format("truetype")}` });
}
