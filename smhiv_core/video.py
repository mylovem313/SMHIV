"""
Video processor - Read and write using OpenCV and FFmpeg
"""

import os
import cv2
import subprocess
import tempfile
import numpy as np
from pathlib import Path


class VideoProcessor:
    """Video processor for reading and writing"""
    
    SUPPORTED_FORMATS = ['.mp4', '.avi', '.mov', '.wmv', '.mkv', '.m4v', '.webm']
    
    @staticmethod
    def check_ffmpeg():
        """Check if FFmpeg is installed"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    @staticmethod
    def validate_video(video_path: str) -> bool:
        """Validate video file"""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        ext = Path(video_path).suffix.lower()
        if ext not in VideoProcessor.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {ext}")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        cap.release()
        return True
    
    @staticmethod
    def get_video_info(video_path: str) -> dict:
        """Get video information"""
        cap = cv2.VideoCapture(video_path)
        
        info = {
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'total_frames': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'fourcc': int(cap.get(cv2.CAP_PROP_FOURCC)),
            'duration': 0
        }
        
        if info['fps'] > 0:
            info['duration'] = info['total_frames'] / info['fps']
        
        # Calculate maximum capacity (each pixel holds 3 LSB bits)
        info['max_bytes'] = (info['width'] * info['height'] * info['total_frames'] * 3) // 8
        
        cap.release()
        return info
    
    @staticmethod
    def read_frames(video_path: str):
        """Read video frames one by one"""
        cap = cv2.VideoCapture(video_path)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            yield frame
        
        cap.release()
    
    @staticmethod
    def extract_audio(video_path: str, temp_dir: str) -> str:
        """Extract audio from video"""
        audio_path = os.path.join(temp_dir, "audio.aac")
        
        cmd = [
            'ffmpeg', '-i', video_path,
            '-vn', '-acodec', 'copy',
            '-y', audio_path
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True)
            if os.path.exists(audio_path):
                return audio_path
        except subprocess.CalledProcessError:
            pass
        
        return None
    
    @staticmethod
    def build_video(frames_path: str, output_path: str, fps: float, 
                   audio_path: str = None, codec: str = 'libx264'):
        """Build video from frames using FFmpeg"""
        cmd = [
            'ffmpeg',
            '-framerate', str(fps),
            '-i', os.path.join(frames_path, 'frame_%06d.png'),
            '-c:v', codec,
            '-pix_fmt', 'yuv420p',
            '-y'
        ]
        
        if audio_path and os.path.exists(audio_path):
            cmd.extend(['-i', audio_path, '-c:a', 'aac', '-shortest'])
        
        cmd.append(output_path)
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise RuntimeError(f"Failed to build video: {result.stderr}")
