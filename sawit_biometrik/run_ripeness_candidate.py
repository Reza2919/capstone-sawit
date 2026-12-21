"""Full local candidate with a separate spatially associated ripeness model."""
from pathlib import Path
from types import SimpleNamespace
import cv2,torch
from capstone_local import execute
if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik'
 torch.set_num_threads(4);cv2.setNumThreads(1)
 execute(SimpleNamespace(weights=str(base/'output_accumulation_trial_20261204/training/weights/best.pt'),ripeness_weights=str(base/'best.pt'),video=str(base/'tbsnew.mp4'),out=str(base/'output_candidate_ripeness_20261205'),reference=None,photos=str(base/'foto_pendaftaran'),identities=str(base/'foto_pendaftaran/identities.json'),device='cuda',cpu_threads=4,feature_preprocessing='resnet_default',feature_roi_source='detector',tracker=str(base/'trackers/bytetrack_candidate.yaml')))
