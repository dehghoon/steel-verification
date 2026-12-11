"""Run with Core packages/python and W-Section backend on PYTHONPATH."""
import base64
import hashlib
import json
import lzma
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services.cisc import CiscDatasetService
from app.services.sel01_cisc_source import CoreCiscDatasetService, cisc_service_from_settings

COMMIT='a'*40
DATA=json.dumps(dict(dataset_version='test-cisc-v1', source='CISC', units={'length':'mm'}, sections=[
    {'id':'S1','designation':'W1','family':'W','properties':{},'source':'CISC','dataset_version':'test-cisc-v1', 'units':{'length':'mm'}}
])).encode()

class SteelTests(unittest.TestCase):
    def test_default_unchanged(self):
        with patch.dict(os.environ, {'SEL01_CORE_CISC_DATASET_DIR':''}):
            s=cisc_service_from_settings('/legacy/path')
            self.assertIs(type(s),CiscDatasetService)
            self.assertEqual(str(s.path),'/legacy/path')
    def test_pinned_core_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);compressed=lzma.compress(DATA)
            (root/'001.xzpart').write_bytes(base64.b64encode(compressed))
            (root/'manifest.json').write_text(json.dumps(dict(compression='xz',encoding='base64',
                xz_sha256=hashlib.sha256(compressed).hexdigest(),
                normalized_json_sha256=hashlib.sha256(DATA).hexdigest(),record_count=1)))
            with patch.dict(os.environ, {'SEL01_CORE_CISC_DATASET_DIR':d,'SEL01_CORE_CISC_COMMIT':COMMIT,'SEL01_CORE_CISC_SHA256':hashlib.sha256(DATA).hexdigest()}):
                service=cisc_service_from_settings('/legacy/path')
                self.assertIsInstance(service,CoreCiscDatasetService)
                self.assertEqual(service.dataset_version(),'test-cisc-v1')
            (root/'001.xzpart').write_text('AAAA')
            with self.assertRaises(Exception): service.dataset_version()
    def test_missing_commit_fails(self):
        with patch.dict(os.environ, {'SEL01_CORE_CISC_DATASET_DIR':'/tmp/none','SEL01_CORE_CISC_COMMIT':''}):
            with self.assertRaises(Exception):cisc_service_from_settings('/legacy/path')
