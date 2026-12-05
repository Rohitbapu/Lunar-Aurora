"""
Real MobileNetV2 Transfer-Learning Pipeline for Lunar Aurora Carving Card Classifier.

- Reads class names and strict output order from src/frontend_webxr/assets/vision_model/carving_signatures.json
- Reads real training images ONLY from data/cards/<class_name>/*.jpg|*.jpeg|*.png
- Splits strictly by CAPTURE SESSION (folder or filename prefix), never by random frame
- Evaluates TWO separate held-out sets and writes confusion matrix PNGs + metrics JSON to docs/screenshots/:
  (a) held-out SESSION accuracy on train cards under different lighting
  (b) held-out CARD accuracy on the unseen heldout card photos
- Exports TF.js quantized model (< 4 MB) to src/frontend_webxr/assets/vision_model/ and runs parity gate (<= 3.0 pp) on both splits
- Stops immediately with exact capture guidance if data/cards/ is missing or empty (never synthesizes data)
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from typing import Dict, List, Tuple

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_DATA_DIR = os.path.join(REPO_ROOT, "data", "cards")
SIGNATURES_PATH = os.path.join(REPO_ROOT, "src", "frontend_webxr", "assets", "vision_model", "carving_signatures.json")
MODEL_CLASSES_PATH = os.path.join(REPO_ROOT, "src", "frontend_webxr", "assets", "vision_model", "model_classes.json")
EXPORT_DIR = os.path.join(REPO_ROOT, "src", "frontend_webxr", "assets", "vision_model")
SCREENSHOTS_DIR = os.path.join(REPO_ROOT, "docs", "screenshots")
CONFIDENCE_THRESHOLD = 0.82
IMAGE_EXTS = (".jpg", ".jpeg", ".png")
EXPECTED_CLASSES = [
    "background",
    "draupadi_ratha",
    "elephant",
    "bhima_ratha",
    "dharmaraja_ratha",
]


def load_ordered_classes(
    signatures_path: str = SIGNATURES_PATH,
    model_classes_path: str = MODEL_CLASSES_PATH,
) -> List[Dict]:
    if not os.path.exists(signatures_path):
        raise FileNotFoundError(f"Missing class manifest: {signatures_path}")
    with open(signatures_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    classes = sorted(cfg.get("classes", []), key=lambda c: c["class_index"])
    if len(classes) != len(EXPECTED_CLASSES):
        raise ValueError(
            f"Expected {len(EXPECTED_CLASSES)} classes in {signatures_path}, got {len(classes)}"
        )
    for expected_idx, item in enumerate(classes):
        if item.get("class_index") != expected_idx:
            raise ValueError(
                f"Non-contiguous class_index in {signatures_path}: expected {expected_idx}, got {item.get('class_index')}"
            )
    sig_ids = [c["id"] for c in classes]
    if sig_ids != EXPECTED_CLASSES:
        raise ValueError(
            f"Class order mismatch between EXPECTED_CLASSES={EXPECTED_CLASSES} and {signatures_path}={sig_ids}"
        )

    if os.path.exists(model_classes_path):
        with open(model_classes_path, "r", encoding="utf-8") as f:
            mc = json.load(f)
        mc_ids = mc.get("classes", [])
        if mc_ids != sig_ids:
            raise ValueError(
                f"Class order mismatch between {model_classes_path}={mc_ids} and {signatures_path}={sig_ids}"
            )
    return classes


def is_heldout_card_session(session_name: str) -> bool:
    """Returns True when a capture session belongs to the unseen heldout card shoot ('heldout')."""
    raw = session_name.split("::", 1)[-1].strip().lower()
    return "heldout" in raw


def extract_capture_session(class_dir: str, file_path: str) -> str:
    """
    Infers capture session / video group without allowing random-frame leakage:
    1) If image lives in a subfolder (e.g. data/cards/yali_pillar/session_01/img01.jpg), session = "session_01"
    2) Otherwise extract prefix before '_frame' / '-frame' / '_v' / '_' (e.g. 'vidA_001.jpg' -> 'vidA')
    """
    rel = os.path.relpath(file_path, class_dir)
    parts = rel.replace("\\", "/").split("/")
    if len(parts) >= 2:
        return parts[0]

    stem = os.path.splitext(parts[0])[0]
    m = re.match(r"^([A-Za-z0-9-]+?)(?:_frame|_f|_clip|[-_]\d+)$", stem, re.IGNORECASE)
    if m:
        return m.group(1)
    if "_" in stem:
        return stem.split("_", 1)[0]
    return stem


def print_capture_instructions(expected_classes: List[str], reason: str):
    print("\n" + "=" * 76)
    print(" STOPPED: REAL CARVING CARD DATASET MISSING OR INCOMPLETE")
    print("=" * 76)
    print(f"Reason: {reason}\n")
    print("Per project rules, synthetic images or placeholder training will NOT be run.")
    print(f"Create the folder structure under:\n  {DEFAULT_DATA_DIR}\n")
    print(f"Required {len(expected_classes)} folders & class names (exact match to carving_signatures.json & model_classes.json):")
    for idx, cls in enumerate(expected_classes):
        print(f"  [{idx}] data/cards/{cls}/")
    print("\nRecommended minimum real photo capture protocol BEFORE training:")
    print("  1. Print the 12 matte carving cards from docs/carving_cards/print_carving_cards.html (A4 duplex).")
    print("  2. Keep the 2 train cards (__train_1, __train_2) strictly separate from the heldout H cards:")
    print("     - Sessions 1 to 4 (<class>__session_01..04.mp4): film ONLY train_1 & train_2 across varied angles & lighting.")
    print("       One session is held out via GroupShuffleSplit for Metric (a): held-out SESSION accuracy.")
    print("     - Held-out card shoot (<class>__heldout.mp4): film ONLY the unseen H card on a different day/lighting")
    print("       for Metric (b): held-out CARD accuracy (tests generalisation to a photo of the same structure never seen).")
    print("  3. Conditions across sessions:")
    print("     - Angles: frontal (0 deg), oblique (+/-30 deg tilt), portrait & landscape orientation.")
    print("     - Distances: 20 cm close-up, 40 cm typical hold, 65 cm arm's-length.")
    print("     - Background class: MUST include blank matte cardstock, printed card backs,")
    print("       granite walls, desk surfaces, hands, and ambient clutter (no card fronts).")
    print("  4. Extract frames every 0.25s from raw videos:")
    print("     python tools/extract_frames.py path/to/videos/ --out-dir data/cards --interval 0.25")
    print("\nThen install training dependencies (CPU or WSL2, as recent TensorFlow dropped native Windows GPU):")
    print("  pip install -r src/backend/requirements-train.txt")
    print("  python src/backend/train_classifier.py --data-dir data/cards\n")


def scan_dataset(data_dir: str, class_names: List[str]) -> Tuple[List[str], List[int], List[str], Dict]:
    if not os.path.isdir(data_dir):
        print_capture_instructions(class_names, f"Directory does not exist: {data_dir}")
        sys.exit(1)

    paths: List[str] = []
    labels: List[int] = []
    groups: List[str] = []
    stats = {}

    for idx, cls_name in enumerate(class_names):
        cls_dir = os.path.join(data_dir, cls_name)
        if not os.path.isdir(cls_dir):
            print_capture_instructions(class_names, f"Missing class directory: {cls_dir}")
            sys.exit(1)

        cls_files = []
        for root, _, files in os.walk(cls_dir):
            for fn in sorted(files):
                if fn.lower().endswith(IMAGE_EXTS):
                    cls_files.append(os.path.join(root, fn))

        if len(cls_files) == 0:
            print_capture_instructions(class_names, f"Class directory is empty (0 images): {cls_dir}")
            sys.exit(1)

        train_card_sessions = set()
        heldout_card_sessions = set()
        for fp in cls_files:
            sess_raw = extract_capture_session(cls_dir, fp)
            sess = f"{cls_name}::{sess_raw}"
            paths.append(fp)
            labels.append(idx)
            groups.append(sess)
            if is_heldout_card_session(sess_raw):
                heldout_card_sessions.add(sess)
            else:
                train_card_sessions.add(sess)

        if len(train_card_sessions) < 2:
            print_capture_instructions(
                class_names,
                f"Class '{cls_name}' has fewer than 2 train-card capture sessions ({sorted(train_card_sessions)}); need >= 2 for held-out SESSION evaluation (Metric a).",
            )
            sys.exit(1)
        if cls_name != "background" and len(heldout_card_sessions) < 1:
            print_capture_instructions(
                class_names,
                f"Class '{cls_name}' is missing a 'heldout' session folder for unseen H card evaluation (Metric b).",
            )
            sys.exit(1)

        stats[cls_name] = {
            "images": len(cls_files),
            "train_card_sessions": sorted(s.split("::", 1)[1] for s in train_card_sessions),
            "heldout_card_sessions": sorted(s.split("::", 1)[1] for s in heldout_card_sessions),
        }

    return paths, labels, groups, stats


def split_by_capture_session(paths: List[str], labels: List[int], groups: List[str], class_names: List[str], test_fraction: float = 0.25):
    from sklearn.model_selection import GroupShuffleSplit

    train_idx_all: List[int] = []
    heldout_session_idx_all: List[int] = []
    heldout_card_idx_all: List[int] = []

    print("\n[Split] Splitting strictly per class into train, (a) held-out SESSION, and (b) held-out CARD:")
    for cls_idx, cls_name in enumerate(class_names):
        cls_indices = [i for i, y in enumerate(labels) if y == cls_idx]
        train_card_indices = [i for i in cls_indices if not is_heldout_card_session(groups[i])]
        card_hold_indices = [i for i in cls_indices if is_heldout_card_session(groups[i])]

        tc_groups = [groups[i] for i in train_card_indices]
        splitter = GroupShuffleSplit(n_splits=1, test_size=test_fraction, random_state=42)
        tr_local, te_local = next(splitter.split(train_card_indices, [labels[i] for i in train_card_indices], tc_groups))

        tr_glob = [train_card_indices[i] for i in tr_local]
        te_glob = [train_card_indices[i] for i in te_local]
        tr_sessions = sorted({groups[i].split("::", 1)[1] for i in tr_glob})
        te_sessions = sorted({groups[i].split("::", 1)[1] for i in te_glob})
        hc_sessions = sorted({groups[i].split("::", 1)[1] for i in card_hold_indices})

        assert set(tr_sessions).isdisjoint(set(te_sessions)), f"Session leakage detected in {cls_name}!"
        assert set(tr_glob).isdisjoint(set(card_hold_indices)), f"Heldout-card leakage into train detected in {cls_name}!"
        assert set(te_glob).isdisjoint(set(card_hold_indices)), f"Heldout-card mixed into heldout-session split in {cls_name}!"
        print(
            f"  - {cls_name}: Train={len(tr_glob)} imgs {tr_sessions} | "
            f"(a) Held-out SESSION={len(te_glob)} imgs {te_sessions} | "
            f"(b) Held-out CARD={len(card_hold_indices)} imgs {hc_sessions}"
        )
        train_idx_all.extend(tr_glob)
        heldout_session_idx_all.extend(te_glob)
        heldout_card_idx_all.extend(card_hold_indices)

    return train_idx_all, heldout_session_idx_all, heldout_card_idx_all


def load_image_tensor(path: str):
    import numpy as np
    from PIL import Image

    with Image.open(path) as img:
        rgb = img.convert("RGB").resize((224, 224))
        arr = np.asarray(rgb, dtype=np.float32)
    return (arr / 127.5) - 1.0


def build_and_train(data_dir: str, epochs: int, batch_size: int):
    import numpy as np
    import tensorflow as tf
    import tensorflowjs as tfjs
    import matplotlib.pyplot as plt
    from sklearn.metrics import confusion_matrix, classification_report, accuracy_score

    ordered = load_ordered_classes()
    class_names = [c["id"] for c in ordered]
    paths, labels, groups, _ = scan_dataset(data_dir, class_names)
    train_idx, sess_test_idx, card_test_idx = split_by_capture_session(paths, labels, groups, class_names)

    x_train = np.stack([load_image_tensor(paths[i]) for i in train_idx], axis=0)
    y_train = np.array([labels[i] for i in train_idx], dtype=np.int32)
    x_sess_test = np.stack([load_image_tensor(paths[i]) for i in sess_test_idx], axis=0)
    y_sess_test = np.array([labels[i] for i in sess_test_idx], dtype=np.int32)
    x_card_test = np.stack([load_image_tensor(paths[i]) for i in card_test_idx], axis=0) if card_test_idx else None
    y_card_test = np.array([labels[i] for i in card_test_idx], dtype=np.int32) if card_test_idx else None

    # Real camera invariance augmentations (rotation, brightness, perspective/zoom, gentle box blur)
    aug_layer = tf.keras.Sequential([
        tf.keras.layers.RandomRotation(0.08),
        tf.keras.layers.RandomBrightness(0.2, value_range=(-1.0, 1.0)),
        tf.keras.layers.RandomZoom((-0.12, 0.12)),
        tf.keras.layers.RandomTranslation(0.06, 0.06),
    ], name="card_augmentation")

    def augment_fn(x, y):
        x = aug_layer(x, training=True)
        # Occasional slight blur simulating hand motion on mobile camera
        if tf.random.uniform(()) < 0.25:
            x = tf.nn.avg_pool2d(tf.expand_dims(x, 0), ksize=3, strides=1, padding="SAME")[0]
        return tf.clip_by_value(x, -1.0, 1.0), y

    train_ds = (
        tf.data.Dataset.from_tensor_slices((x_train, y_train))
        .shuffle(len(x_train), seed=42)
        .map(augment_fn, num_parallel_calls=tf.data.AUTOTUNE)
        .batch(batch_size)
        .prefetch(tf.data.AUTOTUNE)
    )

    base = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False

    inputs = tf.keras.Input(shape=(224, 224, 3), name="card_input")
    feat = base(inputs, training=False)
    feat = tf.keras.layers.GlobalAveragePooling2D()(feat)
    feat = tf.keras.layers.Dropout(0.3)(feat)
    outputs = tf.keras.layers.Dense(len(class_names), activation="softmax", name="carving_probs")(feat)
    model = tf.keras.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=3e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    model.fit(train_ds, epochs=epochs, verbose=2)

    # Evaluate Metric (a): held-out SESSION accuracy on train cards under different lighting
    sess_probs = model.predict(x_sess_test, batch_size=batch_size, verbose=0)
    assert sess_probs.shape[1] == len(class_names), "Model output class count mismatch!"
    y_sess_pred = np.argmax(sess_probs, axis=1)
    sess_acc = float(accuracy_score(y_sess_test, y_sess_pred))
    sess_cm = confusion_matrix(y_sess_test, y_sess_pred, labels=list(range(len(class_names))))
    sess_report = classification_report(
        y_sess_test, y_sess_pred, target_names=class_names, labels=list(range(len(class_names))), output_dict=True, zero_division=0
    )

    print(f"\n=== (a) HELD-OUT SESSION ACCURACY (train cards, different lighting): {sess_acc * 100:.2f}% ===")
    if sess_acc < 0.90:
        print("[HONEST REPORT] Held-out SESSION accuracy is below 90%. Threshold (0.82) and split were NOT altered.")
    print(classification_report(y_sess_test, y_sess_pred, target_names=class_names, labels=list(range(len(class_names))), zero_division=0))

    # Evaluate Metric (b): held-out CARD accuracy on unseen heldout photos (generalisation to unseen photo of same structure)
    card_acc = None
    card_cm = None
    card_report = None
    card_probs = None
    if x_card_test is not None and len(card_test_idx) > 0:
        card_probs = model.predict(x_card_test, batch_size=batch_size, verbose=0)
        y_card_pred = np.argmax(card_probs, axis=1)
        card_acc = float(accuracy_score(y_card_test, y_card_pred))
        card_cm = confusion_matrix(y_card_test, y_card_pred, labels=list(range(len(class_names))))
        card_report = classification_report(
            y_card_test, y_card_pred, target_names=class_names, labels=list(range(len(class_names))), output_dict=True, zero_division=0
        )
        print(f"\n=== (b) HELD-OUT CARD ACCURACY (unseen heldout photos): {card_acc * 100:.2f}% ===")
        if card_acc < 0.90:
            print("[HONEST REPORT] Held-out CARD accuracy is below 90%. Threshold (0.82) and split were NOT altered.")
        print(classification_report(y_card_test, y_card_pred, target_names=class_names, labels=list(range(len(class_names))), zero_division=0))

    def _save_cm(matrix, title: str, out_file: str):
        fig, ax = plt.subplots(figsize=(7, 6))
        im = ax.imshow(matrix, cmap="Blues")
        ax.set_xticks(range(len(class_names)))
        ax.set_yticks(range(len(class_names)))
        ax.set_xticklabels(class_names, rotation=35, ha="right")
        ax.set_yticklabels(class_names)
        ax.set_xlabel("Predicted Class")
        ax.set_ylabel("True Class")
        ax.set_title(title)
        for r in range(len(class_names)):
            for c in range(len(class_names)):
                ax.text(c, r, str(matrix[r, c]), ha="center", va="center", color="white" if matrix[r, c] > matrix.max() / 2 else "black")
        fig.colorbar(im, ax=ax)
        fig.tight_layout()
        fig.savefig(out_file, dpi=150)
        plt.close(fig)

    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    cm_path = os.path.join(SCREENSHOTS_DIR, "vision_confusion_matrix.png")
    _save_cm(sess_cm, f"(a) Held-out SESSION Confusion Matrix (Acc={sess_acc * 100:.1f}%)", cm_path)
    cm_card_path = os.path.join(SCREENSHOTS_DIR, "vision_confusion_matrix_heldout_card.png")
    if card_cm is not None:
        _save_cm(card_cm, f"(b) Held-out CARD Confusion Matrix (Acc={card_acc * 100:.1f}%)", cm_card_path)

    # Export TF.js quantized model (< 4 MB)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for fn in os.listdir(EXPORT_DIR):
        if fn == "model.json" or fn.endswith(".bin"):
            os.remove(os.path.join(EXPORT_DIR, fn))

    tfjs.converters.save_keras_model(model, EXPORT_DIR, quantization_dtype_map={"uint8": "*"})
    total_bytes = sum(
        os.path.getsize(os.path.join(EXPORT_DIR, f))
        for f in os.listdir(EXPORT_DIR)
        if f == "model.json" or fn.endswith(".bin")
    )
    total_mb = total_bytes / (1024.0 * 1024.0)
    print(f"[Export] TF.js model + shards size: {total_mb:.2f} MB")
    assert total_mb < 4.0, f"Exported TF.js bundle ({total_mb:.2f} MB) exceeded 4 MB limit!"

    manifest_path = os.path.join(EXPORT_DIR, "model_classes.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({"classes": class_names}, f, indent=2)

    exported_sess_acc, sess_gap_pp = verify_exported_tfjs_accuracy(
        EXPORT_DIR, x_sess_test, y_sess_test, keras_acc=sess_acc, batch_size=batch_size, max_gap_pp=3.0,
        split_label="Metric (a) Held-out SESSION",
    )
    exported_card_acc, card_gap_pp = (None, None)
    if x_card_test is not None and card_acc is not None:
        exported_card_acc, card_gap_pp = verify_exported_tfjs_accuracy(
            EXPORT_DIR, x_card_test, y_card_test, keras_acc=card_acc, batch_size=batch_size, max_gap_pp=3.0,
            split_label="Metric (b) Held-out CARD",
        )

    # Log sample held-out CARD predictions (fallback to held-out SESSION samples if empty)
    sample_indices = card_test_idx if card_test_idx else sess_test_idx
    sample_probs = card_probs if card_probs is not None else sess_probs
    print("\n=== SAMPLE HELD-OUT PREDICTIONS ===")
    sample_preds = []
    for i in range(min(5, len(sample_indices))):
        idx_sample = sample_indices[i]
        pred_vec = sample_probs[i]
        top_idx = int(np.argmax(pred_vec))
        top_conf = float(pred_vec[top_idx])
        entry = {
            "image": os.path.relpath(paths[idx_sample], REPO_ROOT),
            "true_class": class_names[labels[idx_sample]],
            "predicted_class": class_names[top_idx],
            "softmax_confidence": round(top_conf, 4),
            "passes_0_82_threshold": top_conf >= CONFIDENCE_THRESHOLD,
        }
        sample_preds.append(entry)
        print(" ", entry)

    metrics_payload = build_metrics_payload(
        class_names=class_names,
        confidence_threshold=CONFIDENCE_THRESHOLD,
        tfjs_bundle_mb=total_mb,
        train_count=len(train_idx),
        sess_acc=sess_acc,
        exported_sess_acc=exported_sess_acc,
        sess_gap_pp=sess_gap_pp,
        sess_count=len(sess_test_idx),
        sess_sessions=sorted({groups[i].split("::", 1)[1] for i in sess_test_idx}),
        sess_report=sess_report,
        card_acc=card_acc,
        exported_card_acc=exported_card_acc,
        card_gap_pp=card_gap_pp,
        card_count=len(card_test_idx),
        card_sessions=sorted({groups[i].split("::", 1)[1] for i in card_test_idx}),
        card_report=card_report,
        sample_preds=sample_preds,
    )
    metrics_path = os.path.join(SCREENSHOTS_DIR, "vision_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)
    print(f"[Metrics] Saved {cm_path}, {cm_card_path}, and {metrics_path}")


def build_metrics_payload(
    *,
    class_names: List[str],
    confidence_threshold: float,
    tfjs_bundle_mb: float,
    train_count: int,
    sess_acc: float,
    exported_sess_acc: float,
    sess_gap_pp: float,
    sess_count: int,
    sess_sessions: List[str],
    sess_report: Dict,
    card_acc: float,
    exported_card_acc: float,
    card_gap_pp: float,
    card_count: int,
    card_sessions: List[str],
    card_report: Dict,
    sample_preds: List[Dict],
) -> Dict:
    return {
        "schema_version": 2,
        "confidence_threshold": confidence_threshold,
        "tfjs_bundle_mb": round(tfjs_bundle_mb, 3),
        "classes": class_names,
        "train_count": train_count,
        "heldout_session_metrics": {
            "label": "(a) Held-out SESSION accuracy on train cards under different lighting",
            "accuracy": round(sess_acc, 4),
            "accuracy_pct": round(sess_acc * 100.0, 2),
            "exported_tfjs_accuracy": round(exported_sess_acc, 4),
            "exported_tfjs_accuracy_pct": round(exported_sess_acc * 100.0, 2),
            "tfjs_accuracy_gap_pp": round(sess_gap_pp, 3),
            "sample_count": sess_count,
            "sessions_evaluated": sess_sessions,
            "classification_report": sess_report,
        },
        "heldout_card_metrics": {
            "label": "(b) Held-out CARD accuracy on unseen heldout photos (tests generalisation to a photo of the same structure the model never saw)",
            "accuracy": round(card_acc, 4) if card_acc is not None else None,
            "accuracy_pct": round(card_acc * 100.0, 2) if card_acc is not None else None,
            "exported_tfjs_accuracy": round(exported_card_acc, 4) if exported_card_acc is not None else None,
            "exported_tfjs_accuracy_pct": round(exported_card_acc * 100.0, 2) if exported_card_acc is not None else None,
            "tfjs_accuracy_gap_pp": round(card_gap_pp, 3) if card_gap_pp is not None else None,
            "sample_count": card_count,
            "sessions_evaluated": card_sessions,
            "classification_report": card_report,
        },
        "heldout_samples": sample_preds,
    }


def verify_exported_tfjs_accuracy(
    export_dir: str,
    x_test,
    y_test,
    keras_acc: float,
    batch_size: int,
    max_gap_pp: float = 3.0,
    split_label: str = "Held-out",
) -> Tuple[float, float]:
    """
    Reloads the uint8-quantized TF.js Layers model (model.json + .bin shards),
    evaluates it on a held-out split, and fails loudly if accuracy drifts by more
    than max_gap_pp percentage points from the pre-export Keras model.
    """
    import numpy as np
    import tensorflowjs as tfjs
    from sklearn.metrics import accuracy_score

    model_json_path = os.path.join(export_dir, "model.json")
    if not os.path.exists(model_json_path):
        raise FileNotFoundError(f"Exported TF.js manifest missing: {model_json_path}")

    try:
        exported_model = tfjs.converters.load_keras_model(model_json_path)
    except Exception as exc:
        raise RuntimeError(
            f"Failed to reload exported TF.js model from {model_json_path} for parity verification: {exc}"
        ) from exc

    exported_probs = exported_model.predict(x_test, batch_size=batch_size, verbose=0)
    exported_pred = np.argmax(exported_probs, axis=1)
    exported_acc = float(accuracy_score(y_test, exported_pred))
    gap_pp = abs(keras_acc - exported_acc) * 100.0
    print(
        f"[Export Verify - {split_label}] Keras acc: {keras_acc * 100:.2f}% | "
        f"Exported TF.js acc: {exported_acc * 100:.2f}% | "
        f"Gap: {gap_pp:.2f} pp (max allowed: {max_gap_pp:.2f} pp)"
    )
    if gap_pp > max_gap_pp:
        raise RuntimeError(
            f"[{split_label}] Exported TF.js accuracy ({exported_acc * 100:.2f}%) differs by {gap_pp:.2f} percentage points "
            f"from Keras accuracy ({keras_acc * 100:.2f}%), exceeding {max_gap_pp:.2f} pp limit!"
        )
    return exported_acc, gap_pp


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MobileNetV2 5-class Pancha Rathas carving classifier from real photos.")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Path containing 5 <class_name> folders")
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()

    classes = [c["id"] for c in load_ordered_classes()]
    scan_dataset(args.data_dir, classes)
    build_and_train(args.data_dir, epochs=args.epochs, batch_size=args.batch_size)
