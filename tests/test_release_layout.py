import json
from pathlib import Path
import tempfile
import unittest

from release_layout import INDEX, MANIFEST, prepare, sha


class ReleaseLayoutTest(unittest.TestCase):
    def make_layout(self, root, *, remove=None, nested=False):
        root.mkdir()
        (root / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
        store = root / "blobs" / "sha256"
        store.mkdir(parents=True)

        def put(value, media):
            raw = json.dumps(value).encode()
            digest = sha(raw)
            (store / digest[7:]).write_bytes(raw)
            return {"digest": digest, "mediaType": media, "size": len(raw)}

        entries = []
        for arch in ("amd64", "arm64"):
            platform = {"architecture": arch, "os": "linux"}
            config = put(platform, "application/vnd.oci.image.config.v1+json")
            child = put({"config": config, "layers": []}, MANIFEST)
            entries.append({**child, "platform": platform})
            kinds = ["https://spdx.dev/Document", "https://slsa.dev/provenance/v0.2"]
            if arch == "arm64" and remove == "sbom":
                kinds.pop(0)
            att = put({"layers": [
                {"annotations": {"in-toto.io/predicate-type": kind}} for kind in kinds
            ]}, MANIFEST)
            entries.append({
                **att, "platform": {"architecture": "unknown", "os": "unknown"},
                "annotations": {
                    "vnd.docker.reference.type": "attestation-manifest",
                    "vnd.docker.reference.digest": child["digest"],
                },
            })
        if remove == "arm64":
            entries = entries[:2]
        index = {"schemaVersion": 2, "mediaType": INDEX, "manifests": entries}
        descriptor = put(index, INDEX)
        root_index = {"schemaVersion": 2, "manifests": [descriptor]} if nested else index
        (root / "index.json").write_text(json.dumps(root_index))
        return descriptor["digest"]

    def exercise(self, remove=None, nested=False, mismatch=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            layout = root / "layout"
            digest = self.make_layout(layout, remove=remove, nested=nested)
            if mismatch:
                (layout / "blobs" / "sha256" / digest[7:]).write_bytes(b"{}")
            if remove or mismatch:
                with self.assertRaises(ValueError):
                    prepare(layout, digest)
                self.assertFalse((root / "amd64").exists())
            else:
                self.assertEqual(digest, prepare(layout, digest))
                for arch in ("amd64", "arm64"):
                    index = json.loads((root / arch / "index.json").read_text())
                    self.assertEqual([arch], [d["platform"]["architecture"] for d in index["manifests"]])

    def test_buildx_direct_index(self):
        self.exercise()

    def test_buildx_index_descriptor(self):
        self.exercise(nested=True)

    def test_missing_arm64_rejected(self):
        self.exercise(remove="arm64")

    def test_missing_arm64_sbom_rejected(self):
        self.exercise(remove="sbom")

    def test_changed_index_rejected(self):
        self.exercise(mismatch=True)

    def test_malformed_digest_rejected(self):
        for digest in ("", "sha256:" + "A" * 64, "sha256:../" + "a" * 61, '{"containerimage.digest": "x"}'):
            with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
                prepare(Path(temp) / "layout", digest)
