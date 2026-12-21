"""Re-render the full candidate pipeline with presentation-only sidebar HUD."""
from pathlib import Path
from types import SimpleNamespace
import cv2,torch
from capstone_local import execute
if __name__=='__main__':
 base=Path(__file__).resolve().parent
 torch.set_num_threads(4);cv2.setNumThreads(1)
 execute(SimpleNamespace(weights=str(base/'output_accumulation_trial_20261204/training/weights/best.pt'),ripeness_weights=str(base/'best.pt'),video=str(base/'tbsnew.mp4'),out=str(base/'output_dashboard_20261205'),reference=str(base/'output_candidate_ripeness_20261205/photo_reference.json'),photos=None,identities=None,device='cuda',cpu_threads=4,feature_preprocessing='resnet_default',feature_roi_source='detector',tracker=str(base/'trackers/bytetrack_candidate.yaml')))
