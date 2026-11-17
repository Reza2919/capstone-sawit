# Capstone context and working rules

Read CLOUD_HANDOFF.md before changing the project. The user prefers casual Indonesian and concise updates. Make reversible implementation changes directly when requested; do not require repeated approvals for ordinary local work.

## Project and scope

This repository is Reza's SC 1 module in a four-member oil-palm traceability project. The final system integrates with a drone-mounted edge computer. Reza owns TBS detection, physical-scale multi-RoI, biometric features, and bunch re-identification. Yustianas owns ranging/calibration/coordinates, Rafael owns Bio-UID/spatial database/GeoJSON, Haqi owns backend/PWA/system integration.

The latest requested input is still photographs, while retaining biometric recognition. Photo support is not implemented yet; the existing main.py is a video prototype. Do not remove biometric functionality or imply that changing input fixes detector accuracy. Multi-angle photographs must have verified physical bunch IDs. Confirm changes to factory verification acquisition with the team; the original proposal specifies videos at sorting.

## Evidence and accuracy

Never present validation mAP as field or biometric accuracy. The trained model reproduces about 95.49% mAP50 on its provisional validation split but performs poorly on two development videos. Ground-truth curation is provisional and includes uncertain botanical boundaries. Do not claim that all annotations are verified. Do not replace model weights or loosen filters without evidence. A 30% area filter rejects some real close-up bunches but also suppresses scene-sized false detections.

Keep local dataset, weights, original notebook with credential, videos, and outputs out of Git. Do not add credentials to code, notebooks, logs or commits. Cloud jobs cannot use files only present on the powered-off laptop. Do not assume a cloud GPU, the laptop's GPU, camera or sensor access.

## Environment and validation

Linux CPU setup: `bash scripts/setup_cloud.sh`. This installer is intended for Cloud and was not executed on Windows. Local environment `.venv` supports the existing pipeline; `.venv-gpu` supports training on RTX 3050. Both are ignored.

Meaningful regression command: `python -m unittest discover -s sawit_biometrik -p test_pipeline.py -v`. These tests use synthetic inputs/mocks and do not measure model accuracy. Do not start full model training or download the full dataset just to edit photo I/O or integration code. Run relevant checks after changes, not repeated full checks without a reason.

Current scripts include hardcoded Windows dataset/model paths and historical run IDs. Make resource paths configurable when adapting to Cloud; do not invent missing model files or fabricate inference outputs.
