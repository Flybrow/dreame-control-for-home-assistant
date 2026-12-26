"""Journal : adresses de fichiers signées (téléchargement de la carte) jamais écrites en entier."""

import base64
import logging
import os
import zlib

from custom_components.dreame_control.control.log_redact import async_redact_signed_urls
from custom_components.dreame_control.dreame.map import DreameVacuumMapDecoder

SIGNED = "https://dreame-eu.oss-eu-central-1.aliyuncs.com/iot/tmp/map.txt?Expires=1&OSSAccessKeyId=abc&Signature=xyz"


def test_signed_urls_lose_their_query(caplog):
    async_redact_signed_urls()
    async_redact_signed_urls()  # deux fois : un seul filtre
    for name in ("custom_components.dreame_control.dreame.map", "custom_components.dreame_control.dreame.protocol"):
        logger = logging.getLogger(name)
        assert len([f for f in logger.filters if type(f).__name__ == "RedactSignedUrls"]) == 1
        with caplog.at_level(logging.DEBUG, logger=name):
            caplog.clear()
            logger.warning("Request map data from cloud failed %s", SIGNED)
            logger.debug("Get file url result: %s = %s", "map.txt", {"result": {"url": SIGNED}})
            logger.info(f"Recovery map file url: map.txt = {SIGNED}")
        text = caplog.text
        assert "Signature" not in text and "OSSAccessKeyId" not in text, text
        assert "https://dreame-eu.oss-eu-central-1.aliyuncs.com/iot/tmp/map.txt?…" in text
        # Le reste du message est gardé.
        assert "Request map data from cloud failed" in text and "Get file url result: map.txt" in text


def test_unreadable_map_is_not_written_to_the_log(caplog):
    # Avant : la carte entière (plan du logement, noms des pièces), et sa clé si elle est chiffrée.
    plan = base64.b64encode(zlib.compress(b"\0" * 27 + os.urandom(2000) + b'{"name": "Chambre"}')[:-40]).decode()
    assert DreameVacuumMapDecoder.decode_map_partial(plan) is None
    assert DreameVacuumMapDecoder.decode_map_partial(f"{plan},cle-de-la-carte") is None
    assert "failed" in caplog.text
    assert plan[:40] not in caplog.text and "cle-de-la-carte" not in caplog.text
    assert "Tasshack" not in caplog.text  # les rapports d'erreur vont au projet installé


def test_messages_without_url_are_untouched(caplog):
    async_redact_signed_urls()
    logger = logging.getLogger("custom_components.dreame_control.dreame.protocol")
    with caplog.at_level(logging.INFO, logger=logger.name):
        logger.info("Connected %s %d", "robot", 3)
    assert "Connected robot 3" in caplog.text


def test_exceptions_and_tracebacks_lose_the_signature(caplog):
    # Erreur de requests : « …with url: /chemin?Expires=…&Signature=… » (chemin sans schéma),
    # passée en argument ou dans la trace (exc_info).
    async_redact_signed_urls()
    logger = logging.getLogger("custom_components.dreame_control.dreame.protocol")
    error = ConnectionError("HTTPSConnectionPool(host='x', port=443): Max retries exceeded with url: /iot/tmp/map.txt?Expires=1&OSSAccessKeyId=abc&Signature=xyz")
    with caplog.at_level(logging.WARNING, logger=logger.name):
        logger.warning("Unable to get file at %s: %s", SIGNED, error)
        try:
            raise error
        except ConnectionError:
            logger.exception("Téléchargement raté")
    text = caplog.text
    assert "Signature" not in text and "OSSAccessKeyId" not in text, text
    assert "with url: /iot/tmp/map.txt?…" in text
    assert "Téléchargement raté" in text and "ConnectionError" in text
