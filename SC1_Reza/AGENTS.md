# Capstone context and working rules

Latest maturity display request: exactly matang / belum matang / terlalu matang.
kirim_rafael.py maps known predictions to these three names and rejects missing
or UNKNOWN values instead of fabricating a class. 89/100 have model predictions;
11 remain pending maturity review. Of the 89, 77 with known mapping <=TBS_086
were updated on 10.24.8.59; 77 HTTP 200, distinct Bio-UIDs, matching maturity
classes and images confirmed in haqi_payload. Server returns uppercase names
MATANG / BELUM MATANG / TERLALU MATANG. The other 12 classified images await
mapping; 11 unknown images are not updated. Do not claim all 100 updated.
Evidence: sawit_biometrik/output_web_demo_to_100_20261217/three_ripeness_categories.
These are renamed model predictions, not independently verified ground truth.
Eight sender tests passed. UNKNOWN is retained only in historical files/review.

Latest live retry on 2026-12-17 at 10.24.8.59: API now returns
UPDATE_MAINTENANCE / MAINTENANCE_UPDATED. TBS_001–TBS_086 were confirmed
with 86 distinct Bio-UIDs. At TBS_087 the server returned local_id TBS_001
and TBS_001's UID, with image bytes matching TBS_087. Sender stopped.
TBS_001's original image was re-sent and verified in the API response.
TBS_088–TBS_100 were not sent. Need Rafael to fix/confirm mapping for 87–100;
do not claim 100 succeeded. Dashboard not directly verified for this retry.
Audit: output_web_demo_to_100_20261217/delivery_20261217_204305_10_24_8_59
under sawit_biometrik; LATEST_DELIVERY_STATUS.json records current status.
Sender accepts both registration and maintenance responses, still enforcing
requested/local IDs and unique Bio-UIDs. Six response-validation tests passed.

2026-12-17 live send of the 100-image minimal batch was stopped for Bio-UID
collision: response logs TBS_001 and TBS_003–TBS_036 share TBS_001's Bio-UID;
TBS_002 has a separate UID. Do not claim this batch integrated successfully.
Audit: sawit_biometrik/output_web_demo_to_100_20261217/delivery_20261217_013904.
An in-flight request may have reached the server without a response log.
Rafael must inspect/fix the mapping and possible overwritten dashboard data
before another live batch. Sender now validates API response identity and stops
on collisions; four unit tests and replay of actual saved responses passed.

Latest Rafael registration contract (2026-12-17): send only `mode=REGISTRATION`,
`local_id`, `image_base64`, `ripeness` via `kirim_rafael.py`. Rombon supplies
coordinates. Keep fingerprints locally for biometrics; do not remove the feature
extractor or rewrite historical exports. New sender was checked locally on 12
records; the reduced payload has not yet been tested against the live server.

Read CLOUD_HANDOFF.md before changing the project. The user prefers casual Indonesian and concise updates. Make reversible implementation changes directly when requested; do not require repeated approvals for ordinary local work.

## Project and scope

This repository is Reza's SC 1 module in a four-member oil-palm traceability project. The final system integrates with a drone-mounted edge computer. Reza owns TBS detection, physical-scale multi-RoI, biometric features, and bunch re-identification. Yustianas owns ranging/calibration/coordinates, Rafael owns Bio-UID/spatial database/GeoJSON, Haqi owns backend/PWA/system integration.

The latest requested input is still photographs, while retaining biometric recognition. Photo processing and explicit passport enrollment are implemented. Current user priority: finish local capstone; defer external Haqi/Rafael integration tests and TA method changes. Do not remove biometric functionality or imply that changing input fixes detector accuracy. Multi-angle photographs must have verified physical bunch IDs. Confirm changes to factory verification acquisition with the team; the original proposal specifies videos at sorting.

## Evidence and accuracy

Never present validation mAP as field or biometric accuracy. The trained model reproduces about 95.49% mAP50 on its provisional validation split but performs poorly on two development videos. Ground-truth curation is provisional and includes uncertain botanical boundaries. Do not claim that all annotations are verified. Do not replace model weights or loosen filters without evidence. A 30% area filter rejects some real close-up bunches but also suppresses scene-sized false detections.

Keep local dataset, weights, original notebook with credential, videos, and outputs out of Git. Do not add credentials to code, notebooks, logs or commits. Cloud jobs cannot use files only present on the powered-off laptop. Do not assume a cloud GPU, the laptop's GPU, camera or sensor access.

## Environment and validation

Linux CPU setup: `bash scripts/setup_cloud.sh`. This installer is intended for Cloud and was not executed on Windows. Local environment `.venv` supports the existing pipeline; `.venv-gpu` supports training on RTX 3050. Both are ignored.

Meaningful regression command: `python -m unittest discover -s sawit_biometrik -p test_pipeline.py -v`. These tests use synthetic inputs/mocks and do not measure model accuracy. Do not start full model training or download the full dataset just to edit photo I/O or integration code. Run relevant checks after changes, not repeated full checks without a reason.

Current scripts include hardcoded Windows dataset/model paths and historical run IDs. Make resource paths configurable when adapting to Cloud; do not invent missing model files or fabricate inference outputs.

## Latest scope restriction (2026-12-05)

User requests no additional features and wants work constrained to the agreed proposal. Stop expanding experiments/features. Keep the default video limited to passport/track, maturity prediction when explicitly enabled, and identity score; hide AR/contour/texture diagnostic strips. This is a display restriction, not authorization to remove biometric calculations. Preserve existing experimental results. The supplied `proposal new.pdf` contains a capstone summary and a TA method explicitly using YOLO26 `.embed()` (PDF pages 2 and 6). Current ResNet18 hybrid is not that TA implementation. User explicitly confirmed that the active reference is a DIFFERENT TEAM CAPSTONE PROPOSAL, not the supplied TA proposal. That team proposal has not yet been supplied/identified. Request it before judging scope compliance or changing methods; do not silently migrate based on the TA document.

User clarification (2026-12-06): the immediate request is simply to remove unsolicited video branding and diagnostic extras. Keep the video to object boxes, track/passport, maturity prediction and identity score. Do not turn this display cleanup into proposal research, new algorithms, extra feature toggles or another annotation task.
