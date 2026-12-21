"""Run the versioned capstone candidate without modifying the baseline."""
from pathlib import Path
from types import SimpleNamespace
import cv2,torch
from capstone_local import execute

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik'
 torch.set_num_threads(4);cv2.setNumThreads(1)
 args=SimpleNamespace(weights=str(base/'output_accumulation_trial_20261204/training/weights/best.pt'),video=str(base/'tbsnew.mp4'),out=str(base/'output_final_candidate_v2_20261205'),reference=None,photos=str(base/'foto_pendaftaran'),identities=str(base/'foto_pendaftaran/identities.json'),device='cuda',cpu_threads=4,feature_preprocessing='resnet_default',feature_roi_source='detector',tracker=str(base/'output_tracker_ablation_20261205/bytetrack_without_score_fusion.yaml'))
 execute(args)
