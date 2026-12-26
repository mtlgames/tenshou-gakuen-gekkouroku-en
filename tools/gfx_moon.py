"""The title screen's moon without the letters over it, for the step {"moon": box, ...} of tools/gfx.py.

The left limb has no letters: the right one is its mirror image. Between them the letters' place is filled with the average of
the clean ground around, moon and sky apart; the English logo then covers most of it."""
import cv2
import numpy as np


def spread(picture, clean):
    """The average of the clean pixels around each place, of a wider circle where few are near."""
    out, sure = np.zeros_like(picture), np.zeros(picture.shape[:2], np.float32)
    k = clean.astype(np.float32)
    for sigma in (6, 14, 30, 70):
        near = cv2.GaussianBlur(k, (0, 0), sigma)
        mean = cv2.GaussianBlur(picture * k[:, :, None], (0, 0), sigma) / np.maximum(near, 1e-5)[:, :, None]
        part = np.minimum(1 - sure, np.clip(near * 3, 0, 1))
        out, sure = out + mean * part[:, :, None], sure + part
    return out / np.maximum(sure, 1e-5)[:, :, None]


def without_letters(area, step):
    """area: float RGB. step: centre [x, y] and radii [x, y] of the moon, left: letters start here (all within the area)."""
    h, w = area.shape[:2]
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    (cx, cy), (rx, ry), left = step["centre"], step["radii"], step["left"]
    far = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    letters = ((area.min(2) > np.where(far < 1, 236, 110)) & (xx >= left)).astype(np.uint8)
    dirty = (cv2.dilate(letters, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))) > 0) & (xx >= left - 6)

    inside, outside = spread(area, (far < .95) & ~dirty), spread(area, (far > 1.2) & ~dirty)
    out = inside + (outside - inside) * np.clip((far - .98) / .04, 0, 1)[:, :, None]
    noise = np.random.default_rng(1).standard_normal((h, w)).astype(np.float32)
    patches = sum(cv2.GaussianBlur(noise, (0, 0), s) * s * a for s, a in ((3, 14), (9, 34), (20, 40)))
    out += (patches * np.clip((.97 - far) / .1, 0, 1))[:, :, None] * (1, .8, .6)
    # the mirror image of the left limb and its glow, fading in from the middle of the moon to the right
    mirror = cv2.remap(area, np.clip(2 * cx - xx, 0, w - 1).astype(np.float32), yy, cv2.INTER_LINEAR)
    k = np.clip((xx - (2 * cx - left + 6)) / 24, 0, 1) * np.clip((1.3 - far) / .2, 0, 1)
    limb = np.abs(far - 1) < .2                 # above and below, where letters hide the edge too: turned from the clean left
    angle = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    turned = np.where(np.abs(angle) < np.pi - .9, np.sign(angle) * (np.pi - .9), angle)
    edge = cv2.remap(area, (cx + rx * far * np.cos(turned)).astype(np.float32), (cy + ry * far * np.sin(turned)).astype(np.float32),
                     cv2.INTER_LINEAR)
    e = np.clip((.2 - np.abs(far - 1)) / .12, 0, 1) * limb
    out += (edge - out) * e[:, :, None]
    out += (mirror - out) * k[:, :, None]
    soft = cv2.GaussianBlur(np.maximum(dirty, (k > 0) & (xx > cx)).astype(np.float32), (0, 0), 5)
    soft = np.where(dirty, 1, soft)[:, :, None]
    return np.clip(area + (out - area) * soft, 0, 255)
