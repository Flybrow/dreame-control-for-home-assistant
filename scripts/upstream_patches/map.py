"""Cartes du pilote amont (dreame/map.py) : journal, image d'un robot déconnecté, version restaurée."""

from __future__ import annotations

from .tools import ROOT_URL, WORK, edit, replace_once


def patch_map() -> None:
    where = "dreame/map.py"

    def fn(t: str) -> str:
        # Carte illisible (téléchargement coupé, chiffrement inconnu) : l'amont écrivait la carte
        # entière dans le journal, avec sa clé. C'est le plan du logement et le nom des pièces, que
        # l'on recopie ensuite dans un rapport d'erreur public. Sa taille suffit.
        t = replace_once(
            t,
            '                _LOGGER.error("Map data decompression failed: %s\\n%s", ex, raw_data)\n',
            '                _LOGGER.error("Map data decompression failed: %s (%d characters)", ex, len(raw_data))\n',
            where,
        )
        # Le message voisin renvoie vers les rapports d'erreur de ce projet, pas ceux de l'amont.
        t = replace_once(
            t,
            "https://github.com/Tasshack/dreame-vacuum/issues/new?assignees=Tasshack&labels=bug"
            "&template=bug_report.md&title=Map%20data%20decryption%20failed",
            f"{ROOT_URL}/issues",
            where,
        )
        # Version restaurée sans avoir été affichée : son fichier est lu par le gestionnaire de cartes
        # (l'éditeur n'a pas cette méthode : l'ancienne carte restait affichée jusqu'à la suivante).
        t = replace_once(
            t,
            "response = self._get_interim_file_data(recovery_map_info.map_object_name)",
            "response = self.map_manager._get_interim_file_data(recovery_map_info.map_object_name)",
            where,
        )
        # Données de la carte (JSON) d'un robot déconnecté : une image brute, que HA ne sait pas envoyer.
        return replace_once(
            t,
            "    def disconnected_map_image(self) -> bytes:\n        return self._default_map_image\n",
            "    def disconnected_map_image(self) -> bytes:\n        return self.default_map_image\n",
            where,
        )

    edit(WORK / "dreame" / "map.py", fn)
