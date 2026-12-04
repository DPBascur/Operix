from datetime import timedelta
from os import utime
from secrets import token_urlsafe
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils.timezone import now
from rest_framework.test import APIClient

from apps.events.models import Event
from apps.events.test_evidence_stages import EventEvidenceStagesTests, sample_png
from config.access import ADMIN_GROUP, SAFETY_GROUP, VIEWER_GROUP
from operix_engine.rtsp_lab_clips import ClipStore


class RetentionPermissionsQA(EventEvidenceStagesTests):
    def test_permissions_survive_retention(self):
        detail = self.register()
        self.assertEqual(self.upload(self.worker, detail).status_code, 201)
        event = Event.objects.get()
        payload = {
            "analysis_run_id": str(event.analysis_run_id), "frame_index": event.frame_index,
            "video_timestamp_s": str(event.video_timestamp_s), "source": event.source,
        }
        store = ClipStore(self.media, 12, operational=True)
        with patch("operix_engine.rtsp_lab_clips._encode_clip") as encode:
            encode.side_effect = lambda path, *_: path.write_bytes(b"qa-test-clip")
            self.assertEqual(store.save(str(event.pk), payload, [(event.frame_index, b"frame")]), "saved")
        self.assertEqual(self.worker.post(detail + "evidence-status/", {}, format="json").status_code, 204)
        before = self.reader.get(detail).json()
        clip_url = before["evidence_clip"]["url"]
        png_url = before["evidence_url"]
        self.assertEqual(before["evidence_status"], "ready")

        clients = {"anonymous": APIClient(enforce_csrf_checks=True)}
        users = get_user_model().objects
        for role, group in (("admin", ADMIN_GROUP), ("safety", SAFETY_GROUP), ("viewer", VIEWER_GROUP)):
            password = token_urlsafe(30)
            users.create_user(username=role, password=password).groups.add(Group.objects.get_or_create(name=group)[0])
            client = APIClient(enforce_csrf_checks=True)
            csrf = client.get("/api/v1/auth/session/").json()["csrf_token"]
            reply = client.post("/api/v1/auth/login/", {"username": role, "password": password},
                                format="json", HTTP_X_CSRFTOKEN=csrf)
            self.assertEqual(reply.status_code, 200)
            clients[role] = client

        def verify(expired):
            for role, client in clients.items():
                status = {"anonymous": 401, "viewer": 403}.get(role, 200)
                clip_status = status if status != 200 else (404 if expired else 206)
                response = client.get(clip_url, HTTP_RANGE="bytes=0-3")
                self.assertEqual(response.status_code, clip_status)
                if clip_status == 206:
                    self.assertEqual(b"".join(response.streaming_content), b"qa-t")
                png = client.get(png_url)
                self.assertEqual(png.status_code, status)
                if status == 200:
                    self.assertEqual(b"".join(png.streaming_content), sample_png())
                dossier = client.get(detail)
                self.assertEqual(dossier.status_code, status)
                if status == 200:
                    expected = {**before, "evidence_status": "partial", "evidence_clip": None} if expired else before
                    self.assertEqual(dossier.json(), expected)
                print(("after" if expired else "before"), role, "dossier/png/clip", status, status, clip_status)

        clip = store.root / str(event.pk) / str(event.analysis_run_id) / "clip.mp4"
        old = (now() - timedelta(days=2)).timestamp()
        utime(clip, (old, old))
        with store.evidence_slot() as acquired:
            self.assertTrue(acquired)
            self.assertEqual(store.expire(), (0, 0))
        verify(expired=False)
        with store.evidence_slot() as acquired:
            self.assertTrue(acquired)
            self.assertEqual(ClipStore(self.media, 12, retention_days=1, operational=True).expire(), (1, 0))
        verify(expired=True)
        self.assertEqual(Event.objects.count(), 1)
