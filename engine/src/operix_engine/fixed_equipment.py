"""Exclude reviewed false equipment boxes only while their static image agrees."""

import cv2
import numpy as np

from operix_engine.detection import BoundingBox


class FixedEquipment:
    def __init__(self, references):
        self.references = tuple(
            (BoundingBox(*item["box"]), np.frombuffer(bytes.fromhex(item["luma_8x8"]), np.uint8)
             .reshape(8, 8).astype(np.int16))
            for item in references
        )
        self.suppressed = 0

    def __call__(self, observations, frame):
        height, width = frame.shape[:2]
        excluded = set()
        for region, template in self.references:
            matches = {
                index for index, item in enumerate(observations)
                if item.class_name in ("forklift", "pallet_jack") and BoundingBox(
                    item.bounding_box.x_min / width, item.bounding_box.y_min / height,
                    item.bounding_box.x_max / width, item.bounding_box.y_max / height,
                ).iou(region) >= .65
            }
            if not matches:
                continue
            left, right = round(region.x_min * width), round(region.x_max * width)
            top, bottom = round(region.y_min * height), round(region.y_max * height)
            patch = frame[top:bottom, left:right]
            if patch.size == 0:
                continue
            luma = cv2.resize(cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY), (8, 8), interpolation=cv2.INTER_AREA)
            if np.abs(luma - template).mean() <= 3:
                excluded.update(matches)
        self.suppressed += len(excluded)
        return tuple(item for index, item in enumerate(observations) if index not in excluded)
