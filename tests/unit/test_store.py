import tempfile

import pytest

from mlpipe.exceptions import ArtifactStoreError
from mlpipe.store.local import LocalArtifactStore


class TestLocalArtifactStore:
    def setup_method(self):
        self._tmpdir = tempfile.mkdtemp()
        self.store = LocalArtifactStore(root_dir=self._tmpdir)

    def test_put_and_get(self):
        data = b"hello world"
        size = self.store.put("test/file.bin", data)
        assert size == len(data)
        assert self.store.get("test/file.bin") == data

    def test_exists(self):
        assert not self.store.exists("nope.bin")
        self.store.put("exists.bin", b"x")
        assert self.store.exists("exists.bin")

    def test_delete(self):
        self.store.put("del.bin", b"x")
        self.store.delete("del.bin")
        assert not self.store.exists("del.bin")

    def test_get_missing_raises(self):
        with pytest.raises(ArtifactStoreError):
            self.store.get("missing.bin")

    def test_list_prefix(self):
        self.store.put("run1/a.bin", b"a")
        self.store.put("run1/b.bin", b"b")
        self.store.put("run2/c.bin", b"c")
        items = self.store.list_prefix("run1")
        assert len(items) == 2
        assert all("run1" in i for i in items)
