# Pancha Rathas Card Classifier — Training Guide

This guide documents real video capture, frame extraction (`0.25 s`), session-isolated splitting, preprocessing parity (`[-1, 1]`), and **MobileNetV2 TensorFlow.js** export verification for the single-site **Pancha Rathas** companion.

> **Strict Rule:** Do **NOT** generate synthetic training images, cropped web photos, or artificial renders. Train exclusively on real smartphone captures of printed matte cardstock cards.

---

## 1. Canonical 5-Class Schema (`0..4` Exact Order)

`src/frontend_webxr/assets/vision_model/carving_signatures.json`, `src/frontend_webxr/assets/vision_model/model_classes.json`, and `src/backend/train_classifier.py` (`EXPECTED_CLASSES`) enforce identical class indices and fail loudly on any mismatch:

| Index | Class ID | Card Code | Subject |
| :---: | :--- | :--- | :--- |
| `0` | `background` | — | Blank matte cardstock, printed card **backs** (attribution pages), hands, tabletops, walls, granite steps, outdoor clutter |
| `1` | `draupadi_ratha` | `LUNA-CARD-01` | Draupadi Ratha (thatched-hut shaped monolith) |
| `2` | `elephant` | `LUNA-CARD-02` | Monolithic Elephant Sculpture (beside Nakula Sahadeva Ratha) |
| `3` | `bhima_ratha` | `LUNA-CARD-03` | Bhima Ratha (oblong barrel-vaulted monolith) |
| `4` | `dharmaraja_ratha` | `LUNA-CARD-04` | Dharmaraja Ratha (tall three-storey pyramidal *vimana*) |

*(Note: Arjuna Ratha and Nakula Sahadeva Ratha remain tour stops without printed card classes because Arjuna Ratha mirrors Dharmaraja Ratha's tower form closely.)*

---

## 2. Filming Protocol (`4` Training Sessions + `1` Held-Out Session)

1. Print all **12 cards** (`3` per class) from [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html) on heavy uncoated **matte cardstock** (250+ GSM), ensuring front faces contain only the full photograph plus a tiny code strip outside the photo and back faces show Wikimedia Commons attribution + CC BY-SA notice.
2. Keep the two **`train`** cards per class (`__train_1`, `__train_2`, codes `DR-01/02`, `EL-01/02`, `BH-01/02`, `DH-01/02`) physically separate from the **`heldout`** card per class (`__heldout`, suffix **`H`**: `DR-03H`, `EL-03H`, `BH-03H`, `DH-03H`):
   - **Sessions 1 to 4 (`20–30 s` `.mp4` each):** Film ONLY the two **`train`** cards (`train_1` and `train_2`) per class across varied angles (`±30°`), distances (`20–65 cm`), rooms, and lighting (`<class>__session_01.mp4` .. `__session_04.mp4`).
   - **Held-out Session (separate day and lighting):** Film ONLY the single **`heldout` (`H`)** card per class (`<class>__heldout.mp4`, or `__session_05.mp4`), never included in training folds.
   - **Mandatory `background` Coverage:** Film **blank uncoated cardstock sheets** and **printed card backs** alongside hands, tabletops, walls, granite steps, and courtyard floors (`background__session_01.mp4` .. `__session_04.mp4` + `background__heldout.mp4`) so attribution text and paper never false-trigger as a monument class.

---

## 3. Frame Extraction & Session-Level Split Rule

- Extract frames every **`0.25 s`** into **`data/cards/<class>/session_XX/`** (and keep the held-out day clip strictly outside training):
  ```powershell
  python tools/extract_frames.py path/to/raw_card_videos --out-dir data/cards --interval 0.25
  ```
- **Session-Level & Held-Out Card Splitting:** `train_classifier.py` partitions every class into three disjoint splits (`train_sessions ∩ heldout_session == ∅` and `heldout_card` completely unseen during training) and reports **TWO separate labeled metrics** without altering the `0.82` threshold:
  - **(a) Held-out SESSION accuracy (`heldout_session_metrics`):** Evaluates a held-out session folder (`GroupShuffleSplit` on `session_01..04`) containing the **train cards (`__train_1`, `__train_2`)** under different lighting, angles, and rooms.
  - **(b) Held-out CARD accuracy (`heldout_card_metrics`):** Evaluates the unseen **`heldout`** session filming the separate **`H` heldout card photos** (`DR-03H`, `EL-03H`, `BH-03H`, `DH-03H` + `background` if filmed). **Metric (b) explicitly tests generalisation to a photo of the same monument structure the model never saw during training.**

---

## 4. Environment & Training Commands (CPU or WSL2)

> **Windows GPU Note:** Recent TensorFlow releases (`>= 2.11`, including `requirements-train.txt` `2.15–2.18`) no longer support native Windows GPU acceleration. Because this 5-class mobile dataset is small, **train directly on CPU on Windows** or run inside **WSL2** with CUDA if GPU speed is desired.

Install training dependencies in a separate virtual environment (`src/backend/requirements-train.txt`), then train:

```powershell
python -m venv .venv_train
.venv_train\Scripts\activate
pip install -r src/backend/requirements-train.txt

python src/backend/train_classifier.py --data-dir data/cards --epochs 12 --batch-size 16
```

### Generated Output Files & `vision_metrics.json` Schema
- **TF.js Quantized Model (`< 4.0 MB`):** `src/frontend_webxr/assets/vision_model/model.json` + uint8 `.bin` shards
- **Class Manifest:** `src/frontend_webxr/assets/vision_model/model_classes.json`
- **Evaluation Reports:** `docs/screenshots/vision_confusion_matrix.png`, `docs/screenshots/vision_confusion_matrix_heldout_card.png`, and `docs/screenshots/vision_metrics.json`:
```json
{
  "schema_version": 2,
  "confidence_threshold": 0.82,
  "tfjs_bundle_mb": 0.0,
  "classes": ["background", "draupadi_ratha", "elephant", "bhima_ratha", "dharmaraja_ratha"],
  "train_count": 0,
  "heldout_session_metrics": {
    "label": "(a) Held-out SESSION accuracy on train cards under different lighting",
    "accuracy": 0.0,
    "accuracy_pct": 0.0,
    "exported_tfjs_accuracy": 0.0,
    "exported_tfjs_accuracy_pct": 0.0,
    "tfjs_accuracy_gap_pp": 0.0,
    "sample_count": 0,
    "sessions_evaluated": ["session_XX"],
    "classification_report": {}
  },
  "heldout_card_metrics": {
    "label": "(b) Held-out CARD accuracy on unseen heldout photos (tests generalisation to a photo of the same structure the model never saw)",
    "accuracy": 0.0,
    "accuracy_pct": 0.0,
    "exported_tfjs_accuracy": 0.0,
    "exported_tfjs_accuracy_pct": 0.0,
    "tfjs_accuracy_gap_pp": 0.0,
    "sample_count": 0,
    "sessions_evaluated": ["heldout"],
    "classification_report": {}
  },
  "heldout_samples": []
}
```

---

## 5. Preprocessing Parity & Export Quantization Gate

- **Preprocessing Parity (`[-1, 1]`, applied once):** Python `load_image_tensor()` scales `(arr / 127.5) - 1.0`; browser `visionEngine.js` runs `resized.toFloat().div(127.5).sub(1.0)` on identical `224x224` frames before feeding bare MobileNetV2.
- **Exported TF.js Accuracy Gate:** After uint8 quantization, `verify_exported_tfjs_accuracy()` reloads `model.json` + `.bin` via `tfjs.converters.load_keras_model()` and checks parity on **both** Metric `(a)` (held-out SESSION) and Metric `(b)` (held-out CARD). Training fails loudly if accuracy diverges from Keras accuracy by more than **`3.0` percentage points** on either split.
