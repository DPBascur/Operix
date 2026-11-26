import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils.timezone import now
from rest_framework.test import APIClient, APITestCase

from apps.events.test_pair_events import pair_payload

from .models import AnalysisRunSnapshot, CameraLabControl, CameraRevision, CameraRun


class PatternCalibrationTests(APITestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        manifest = Path(root, "manifest.json")
        manifest.write_text(json.dumps({"clips": [
            {"camera_id": "lab-cam-01", "filename": "pattern.mp4", "sha256": "a" * 64},
        ]}), encoding="utf-8")
        self.enterContext(patch.dict(os.environ, {"OPERIX_CAMERA_LAB_ENABLED": "1",
                                                "OPERIX_CAMERA_LAB_CONTROL_DIR": "",
                                                "OPERIX_CAMERA_LAB_MANIFEST": str(manifest)}))
        self.admin = APIClient()
        self.user = get_user_model().objects.create_superuser(username="calibration-test")
        self.admin.force_authenticate(user=self.user)
        self.endpoint = "/api/v1/analysis/cameras/"
        self.camera = self.endpoint + "lab-cam-01/"

    @staticmethod
    def measured_layout():
        return {"dictionary": "DICT_4X4_50", "provenance": "Plano sintético de prueba",
                "markers": [{"id": i, "x_m": x, "y_m": y, "size_m": .5, "rotation_deg": 0}
                            for i, (x, y) in enumerate(((.5, .5), (4, .5), (.5, 4)))]}

    def proposal(self, actor=None):
        layout = self.measured_layout()
        corners = {str(m["id"]): [[(m["x_m"] + dx*.5)/5,(m["y_m"] + dy*.5)/5]
                                    for dx,dy in ((0,0),(1,0),(1,1),(0,1))] for m in layout["markers"]}
        points = [p for quad in corners.values() for p in quad]
        report = {"status": "candidate", "width": 960, "height": 540, "marker_corners": corners,
                  "reference_marker_corners": corners, "quality": {}, "coverage": .4,
                  "image_points": points, "ground_points_m": [[5*x,5*y] for x,y in points],
                  "preview_jpeg": base64.b64encode(b"\xff\xd8\xfftest").decode(),
                  "capture_time": {"captured_at": now().isoformat(), "ordinal": 4, "pts_s": .25}}
        with (patch("apps.analysis.calibration_views._detect", return_value=report),
              patch("apps.analysis.calibration_views._live_source", return_value={})):
            return (actor or self.admin).post(self.camera + "calibration/proposal/", {
                "layout": layout, "revision": 0,
            }, format="json")

    @staticmethod
    def discovery_report():
        return {"status": "requires_review", "marker_corners": {},
                "preview_jpeg": base64.b64encode(b"\xff\xd8\xfftest").decode()}

    def test_manual_capture_requires_same_emission_and_persists_measured_rectangle(self):
        import cv2
        import numpy as np

        media = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media))
        frame = np.random.default_rng(42).integers(0, 256, (540, 960, 3), dtype=np.uint8)
        _, image = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 40])
        report = {**self.discovery_report(), "width": 960, "height": 540,
                  "preview_jpeg": base64.b64encode(image.tobytes()).decode(),
                  "capture_time": {"captured_at": now().isoformat(), "ordinal": 4, "pts_s": .25}}
        with (patch("apps.analysis.calibration_views._detect", return_value=report),
              patch("apps.analysis.calibration_views._live_source", return_value={})):
            result = self.admin.post(self.camera + "calibration/proposal/", {"revision": 0}, format="json")
        self.assertEqual(result.status_code, 200, result.data)
        confirm = self.camera + "calibration/confirm/"
        body = {"manual_id": result.data["manual_id"], "revision": 0, "width_m": 3, "depth_m": 2,
                "zones_reviewed": True, "image_points": [[.2, .2], [.8, .2], [.8, .8], [.2, .8]]}
        wrong = self.admin.post(confirm.replace("01/", "02/"), body, format="json")
        self.assertEqual(wrong.status_code, 409)
        crossed = self.admin.post(confirm, {**body, "image_points": [body["image_points"][i] for i in (0, 2, 1, 3)]},
                                  format="json")
        self.assertEqual(crossed.status_code, 400)
        saved = self.admin.post(confirm, body, format="json")
        self.assertEqual(saved.status_code, 200, saved.data)
        calibration = saved.data["configuration"]["calibration"]
        self.assertEqual(calibration["ground_points_m"][2], [3, 2])
        digest = calibration["manual_evidence"]["preview_sha256"]
        self.assertEqual(hashlib.sha256(Path(media, "calibration-references", f"{digest}.jpg").read_bytes()).hexdigest(), digest)
        self.assertEqual(self.admin.post(confirm, body, format="json").status_code, 409)

    def test_session_discovery_uses_the_owned_video_without_a_layout(self):
        source = SimpleNamespace(
            id=uuid4(), owner_id=self.user.pk, _guard=RLock(), _closed=False, state="ready",
            process=None, source_sha256="b" * 64, video_path=Path("TEST_DATA.mp4"),
            operational_config=lambda: {"zones": [{"polygon": [[0, 0], [0, 1], [1, 1]]}]},
        )
        url = f"/api/v1/analysis/sessions/{source.id}/calibration/proposal/"
        with (patch("apps.analysis.calibration_views.SessionCalibrationView.owned_session", return_value=source),
              patch("apps.analysis.calibration_views._detect", side_effect=lambda *_: self.discovery_report()) as detect):
            result = self.admin.post(url, {"revision": 0}, format="json")
            self.assertEqual(result.status_code, 200, result.data)
            self.assertIsNone(result.data["proposal_id"])
            self.assertIn("discovery_id", result.data)
            self.assertIn("no-store", result["Cache-Control"])
            detect.assert_called_once_with(None, {"video_path": "TEST_DATA.mp4", "discover": True})
            body = {"revision": 0, "layout": self.measured_layout(), "discovery_id": result.data["discovery_id"]}
            source.source_sha256 = "c" * 64
            self.assertEqual(self.admin.post(url, body, format="json").status_code, 409)
            self.assertEqual(detect.call_count, 1)
            source.source_sha256 = "b" * 64
            self.assertEqual(self.admin.post(url, body, format="json").status_code, 200)
            self.assertEqual(detect.call_args.args[1], {"video_path": "TEST_DATA.mp4", "discover": False})

    def test_camera_discovery_ticket_preserves_capture_clock(self):
        from .camera_registry import inventory

        camera = inventory()["lab-cam-01"]
        binding = ["camera", camera.id, {"epoch": 2}, "synthetic-signature"]
        clock = {"fps": 15, "stream_id": "a" * 32}
        with (patch("apps.analysis.calibration_views._camera_binding", return_value=(camera, binding, clock)),
              patch("apps.analysis.calibration_views._live_source", return_value={}),
              patch("apps.analysis.calibration_views._detect", side_effect=lambda *_: self.discovery_report()) as detect):
            route = self.camera + "calibration/proposal/"
            result = self.admin.post(route, {"revision": 0}, format="json")
            self.assertEqual(result.status_code, 200, result.data)
            body = {"revision": 0, "layout": self.measured_layout(), "discovery_id": result.data["discovery_id"]}
            response = self.admin.post(route, body, format="json")
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(detect.call_args.args[1]["clock"], clock)

    def confirm_body(self):
        response = self.proposal()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertTrue(response.data["preview_url"].startswith("data:image/jpeg;base64,"))
        return {"proposal_id": response.data["proposal_id"], "revision": 0,
                "ground_confirmed": True, "zones_reviewed": True,
                "control": {"image_points": [[.2,.3],[.4,.3]], "distance_m": 1,
                            "tolerance_m": .02, "provenance": "Segmento sintético independiente"}}

    def test_confirmation_uses_measured_control_and_preserves_revision(self):
        original = self.confirm_body()
        self.assertFalse(CameraRevision.objects.exists())
        route = self.camera + "calibration/confirm/"
        wrong = deepcopy(original)
        wrong["control"]["distance_m"] = 2
        refused = self.admin.post(route, wrong, format="json")
        self.assertEqual(refused.status_code, 400, refused.data)
        self.assertFalse(CameraRevision.objects.exists())
        accepted = self.admin.post(route, original, format="json")
        self.assertEqual(accepted.status_code, 200, accepted.data)
        cfg = accepted.data["configuration"]["calibration"]
        self.assertAlmostEqual(cfg["pattern_evidence"]["control"]["observed_m"], 1)
        self.assertEqual(cfg["validity_policy"], "GROUND_PATTERN_CONTROL_HUMAN_CONFIRMED")
        self.assertEqual(cfg["version"], 1)
        self.assertEqual(self.admin.post(route, original, format="json").status_code, 409)
        self.assertEqual(CameraRevision.objects.count(), 1)

    def test_anonymous_forged_and_cross_camera_requests_are_rejected(self):
        body = self.confirm_body()
        route = self.camera + "calibration/confirm/"
        self.assertEqual(APIClient().post(route, body, format="json").status_code, 401)
        cross = self.endpoint + "lab-cam-02/calibration/confirm/"
        self.assertEqual(self.admin.post(cross, body, format="json").status_code, 400)
        self.assertEqual(self.admin.post(route, {**body, "proposal_id": body["proposal_id"] + "x"}, format="json").status_code, 400)
        self.assertFalse(CameraRevision.objects.exists())

    def test_active_calibration_saves_next_revision_without_mutating_run(self):
        from .cameras import default_document
        from .camera_registry import inventory

        camera = inventory()["lab-cam-01"]
        document = default_document(camera)
        snapshot = AnalysisRunSnapshot.objects.create(
            id=uuid4(), source_sha256="b" * 64, profile="A", configuration=document, config_sha256="c" * 64,
        )
        run = CameraRun.objects.create(snapshot=snapshot, camera_id=camera.id, active=True,
                                       managed=True, provenance={"sha256": "b" * 64},
                                       playback={"token": "verified-emission"})
        current = {"epoch": 3}
        runtime = {"last_frame_at": now().isoformat()}
        with (
            patch.dict(os.environ, {"OPERIX_CAMERA_LAB_FRAME_CLOCK": "1"}),
            patch("apps.analysis.calibration_views.camera_registry.automatic", return_value=True),
            patch("apps.analysis.lab_control.publisher_ack", return_value="playing"),
            patch("apps.analysis.calibration_views.status_for", return_value=("analyzing", current, runtime)),
            patch("apps.analysis.cameras.status_for", return_value=("analyzing", current, runtime)),
        ):
            body = self.confirm_body()
            current["epoch"] = 4
            route = self.camera + "calibration/confirm/"
            self.assertEqual(self.admin.post(route, body, format="json").status_code, 409)
            current["epoch"] = 3
            run.playback["token"] = "next-clip"
            run.save(update_fields=["playback"])
            self.assertEqual(self.admin.post(route, body, format="json").status_code, 409)
            run.playback["token"] = "verified-emission"
            run.save(update_fields=["playback"])
            self.assertEqual(self.admin.put(self.camera, {"document": document, "revision": 0},
                                            format="json").status_code, 409)
            response = self.admin.post(route, body, format="json")
            self.assertEqual(response.status_code, 200, response.data)
        saved = CameraRevision.objects.get(camera_id=camera.id)
        metadata = saved.document["calibration"]["pattern_evidence"]["capture"]
        self.assertEqual((metadata["run_id"], metadata["epoch"], metadata["ordinal"]), (str(run.pk), 3, 4))
        self.assertEqual(metadata["source_sha256"], "b" * 64)
        self.assertEqual((metadata["width"], metadata["height"]), (960, 540))
        snapshot.refresh_from_db()
        run.refresh_from_db()
        self.assertTrue(run.active)
        self.assertEqual(snapshot.configuration, document)

    def test_authorized_publisher_can_calibrate_before_worker_starts(self):
        from .camera_registry import media_registry
        from .lab_control import playlist_signature

        catalog, _ = media_registry()
        playlist = {"media_ids": ["lab-cam-01"], "repeat": True}
        CameraLabControl.objects.create(pk=1, enabled=True, playlists={"lab-cam-01": playlist},
                                       playback={"lab-cam-01": {"phase": "play", "position": 0,
                                            "token": "verified-emission",
                                            "signature": playlist_signature(playlist, catalog)}})
        with (patch.dict(os.environ, {"OPERIX_CAMERA_LAB_FRAME_CLOCK": "1"}),
              patch("apps.analysis.calibration_views.camera_registry.automatic", return_value=True),
              patch("apps.analysis.lab_control.publisher_ack", return_value="playing") as ack):
            self.assertEqual(self.proposal().status_code, 200)
            ack.return_value = None
            self.assertEqual(self.proposal().status_code, 400)

    @override_settings(EVENT_POST_ENABLED=True)
    def test_camera_invalidated_by_worker_cannot_restart_on_same_calibration(self):
        response = self.admin.post(self.camera + "calibration/confirm/", self.confirm_body(), format="json")
        self.assertEqual(response.status_code, 200, response.data)
        config = response.data["configuration"]
        snapshot = AnalysisRunSnapshot.objects.create(
            id=uuid4(), source_sha256=config["calibration"]["source_sha256"],
            profile="A", configuration=config, config_sha256="a" * 64,
        )
        CameraRun.objects.create(snapshot=snapshot, camera_id="lab-cam-01", active=False,
                                 terminal_state="stopped", metrics={"framing": {"state": "INVALID"}})
        self.assertTrue(self.admin.get(self.camera).data["calibration_requires_reconfirmation"])
        suspended = AnalysisRunSnapshot.objects.create(
            id=uuid4(), source_sha256="b" * 64, profile="A",
            configuration={"rules": []}, config_sha256="b" * 64,
        )
        CameraRun.objects.create(snapshot=suspended, camera_id="lab-cam-01", active=False,
                                 terminal_state="stopped")
        self.assertTrue(self.admin.get(self.camera).data["calibration_requires_reconfirmation"])
        with (patch("apps.analysis.cameras.camera_worker_destination", return_value=("10.0.0.2", "rtsp://10.0.0.2/live")),
              patch("apps.analysis.cameras.subprocess") as worker):
            refused = self.admin.post(self.camera + "start/", {}, format="json")
        self.assertEqual(refused.status_code, 409, refused.data)
        self.assertIn("invalidó", str(refused.data["detail"]))
        worker.Popen.assert_not_called()

    @override_settings(EVENT_POST_ENABLED=True)
    def test_metric_event_must_use_the_confirmed_calibration_in_its_camera_run(self):
        response = self.admin.post(self.camera + "calibration/confirm/", self.confirm_body(), format="json")
        self.assertEqual(response.status_code, 200, response.data)
        config = response.data["configuration"]
        calibration = config["calibration"]
        snapshot = AnalysisRunSnapshot.objects.create(
            id=uuid4(), source_sha256=calibration["source_sha256"], profile="A",
            configuration=config, config_sha256="b" * 64,
        )
        camera_id = "lab-cam-01"
        CameraRun.objects.create(snapshot=snapshot, camera_id=camera_id, provenance={"sha256": "a" * 64})
        payload = pair_payload()
        instant = payload["occurred_at"]
        payload.update(analysis_run_id=str(snapshot.pk), view_id=camera_id, zone_id="frame", source={
            "kind": "lab", "camera_id": camera_id, "video_sha256": "a" * 64,
            "config_sha256": snapshot.config_sha256, "spatial_configuration": config,
            "timestamp_basis": "LAB_RECEPTION_UTC", "capture": {
                "received_at": instant, "processed_at": instant, "source_pts_s": 2.0, "time_basis": "source_pts",
            },
        })
        payload["rule_parameters"].update(distance_unit="m", max_distance=2.0, zone_id="frame")
        payload["observations"]["ground"] = {"method": calibration["method"], "units": "m", "distance": 1.0,
            "person_anchor": [.2,.3], "equipment_target": [.4,.3], "calibration": calibration}
        publisher = APIClient()
        publisher.credentials(HTTP_AUTHORIZATION=f"Bearer {settings.OPERIX_EVENT_PUBLISH_TOKEN}")
        url = "/api/v1/events/"
        persisted = publisher.post(url, payload, format="json")
        self.assertEqual(persisted.status_code, 201, persisted.data)
        altered = deepcopy(payload)
        replaced = deepcopy(calibration)
        altered["observations"]["ground"]["calibration"] = replaced
        replaced.pop("sha256")
        replaced["version"] += 1
        replaced["sha256"] = hashlib.sha256(json.dumps(replaced, sort_keys=True, allow_nan=False).encode()).hexdigest()
        rejected = publisher.post(url, altered, format="json")
        self.assertEqual(rejected.status_code, 400, rejected.data)
        self.assertIn("calibración confirmada", str(rejected.data))
