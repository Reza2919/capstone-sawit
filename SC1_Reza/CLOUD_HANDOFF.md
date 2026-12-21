# Capstone handoff for GitHub and Codex Cloud

## User and project

Muhammad Reza Sugiarto, SC 1, Universitas Trisakti. Project: biometric oil-palm bunch traceability with Virtual RFID and a drone-mounted edge camera. The drone module will combine vision, distance, coordinates and offline storage. Reza's module should integrate with Rafael's database/Bio-UID and Haqi's backend/PWA. Yustianas supplies camera calibration, ranging and spatial coordinates.

Latest scope decision: use photographs as input while retaining biometrics. Photo/folder processing, explicit cropped-photo passport enrollment and video-reference matching are implemented. The capstone_local.py command runs local enrollment/reuse, unverified ripeness, complete video decoding verification, report and JSON export. Do not treat this as a detection-only project. The original proposal specifies 500 field images and 50 factory rotation videos; replacing factory videos also needs a methods update agreed with the team.

## Latest scope restriction (2026-12-05)

User requested no extra features and adherence to the agreed proposal. Further feature expansion/experiments are stopped. Default on-object video cards show only track/passport, available maturity prediction and identity score; diagnostic AR/contour/texture strip is hidden. Existing calculations and evidence are retained. The supplied proposal PDF describes YOLO26 `.embed()` for TA, while this capstone prototype uses ResNet18 hybrid. The user confirmed the active reference is a separate team capstone proposal, not that TA PDF. Obtain the team document before scope decisions; do not equate the methods or silently migrate the capstone.

## Implemented

- YOLO detection, ByteTrack, outer/core ROI, feature extraction, cosine matching, local passport JSON, video HUD, evaluation scaffold.
- Feature vector uses aspect ratio, contour-count approximation, GLCM contrast and pretrained ResNet18 embedding (515 dimensions). This is not yet a validated physical density measurement or triplet-loss-trained biometric model.
- GLCM helper additionally calculates homogeneity and energy. They are not included in matching vectors yet.
- Dataset audit, polygon-to-box conversion, source-name grouping, local/Colab training scripts, detector comparisons and manual-annotation tooling.
- GPU setup and a 50-epoch training run completed locally on RTX 3050, batch 2, imgsz 640.

## Measured results and limitations

The provisional dataset has 4194 images, grouped into 3335 train / 441 validation / 418 test. Source groups are inferred from filenames, not verified physical trees/bunches. Existing augmentations remain on validation/test. Exact duplicate files across original splits were not found, but source video name groups crossed splits before regrouping.

The new checkpoint reproduced mAP50 0.954856 and mAP50-95 0.740046 on 441 validation images / 773 objects. Precision 0.853467, recall 0.926358. These are dataset-validation metrics, not drone field or identity matching accuracy.

On tbsnew.mp4 sampled every 15 frames: old 59 detections / 47 passing geometry, new 14 / 0. On tbsyoutube.mp4: old 15 / 4, new 33 / 0; 24 new detections covered >90% of the image. Counts do not establish accuracy. Video data already used for diagnosis is development data.

Read-only audit of all local labels found no invalid numeric boxes and no polygon conversion mismatches. There are no empty-label negative images. Some training photos legitimately have image-sized bunch boxes. Three preprocessing modes on six frames did not resolve scene-sized predictions. Existing validation metrics reproduced correctly. Generalization/domain mismatch is a supported hypothesis, not a proven sole cause.

Manual annotations were revised several times. The assistant's curated subset uses six close-up frames with 12 working outer-cluster boxes; 16 frames are excluded. Botanical identity/boundaries of dark and upper structures are not independently verified. Metrics from that subset cannot be compared directly to earlier 22-frame metrics. Do not train on these labels as final ground truth without review.

No verified biometric accuracy, Raspberry Pi throughput, INT8 deployment, physical RoI 10 cm, drone integration or end-to-end field results yet.

## Next useful implementation

1. Current priority is local capstone usability and evidence; defer external Haqi/Rafael connection tests at user request. Photo enrollment and video matching exist. Keep observation IDs distinct from local passport IDs and production Bio-UID. See README for current commands.
2. Keep ROI physical size unavailable unless camera calibration and measured range are supplied. Resizing pixels is not physical 10 cm normalization.
3. Define an editable JSON contract for detections, features, provenance, feature-schema version and optional measured location/range to integrate with Rafael/Haqi. UUIDv5 is deterministic only for identical inputs; do not hash changing observations and claim robust identity persistence. Matching needs to decide whether an existing identity applies.
4. Collect field-photo data and verified physical IDs using RENCANA_DATA_LAPANGAN.md. Agree object boundaries with a knowledgeable annotator. Keep independent final test data.

## What is intentionally absent from Git

Python environments, datasets and ZIPs (~433 MB), checkpoint weights, source videos/images, generated videos/images and outputs are local only. The original training.ipynb is excluded because a credential-like assignment was found. Never paste it into chat or publish it. Use the newer training_grouped_colab.ipynb as the tracked notebook.

The proposal DOCX is outside the repository and is not uploaded; this handoff captures relevant scope only. Full chat history and local files do not automatically become available in Cloud.

Cloud can edit code and run mock/synthetic tests without the laptop. Real inference requires explicitly providing approved model and image assets to the cloud environment. Cloud GPU availability is not assumed. Keep weights/data in an appropriate separate asset store with access controls and license/provenance records.

## Starting from a phone

After pushing this repo, connect the GitHub account to Codex and create/select a Cloud environment for it. Use `bash scripts/setup_cloud.sh` if dependencies need setup. This script has not been run in Cloud yet. Then start a task on the repository in Cloud; do not select the laptop host. Review and save changes to GitHub. Connecting the ChatGPT GitHub plugin alone does not configure a Codex Cloud environment.

Suggested first prompt:

> Read AGENTS.md and CLOUD_HANDOFF.md. Implement a configurable photo/image-folder input pipeline retaining biometric features and the video prototype. Use synthetic images and mocks for tests; do not fabricate field accuracy or download missing private assets. Make changes reviewable in GitHub.
