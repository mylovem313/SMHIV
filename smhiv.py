#!/usr/bin/env python3
"""
SMHIV - Secret Message Hide In Video
Video Steganography Tool
Coded by liptoid | Python
"""

import argparse
import sys
import os
import signal
import tempfile
import shutil
import cv2
from pathlib import Path
from getpass import getpass

from colorama import init, Fore, Style
from tqdm import tqdm

from smhiv_core import CryptoHandler, StegoEngine, VideoProcessor

# Initialize colorama
init(autoreset=True)


class Colors:
    """Output colors"""
    SUCCESS = Fore.GREEN
    ERROR = Fore.RED
    WARNING = Fore.YELLOW
    INFO = Fore.BLUE
    RESET = Style.RESET_ALL


def print_success(message: str):
    """Print success message"""
    print(f"{Colors.SUCCESS}[✓] {message}{Colors.RESET}")


def print_error(message: str):
    """Print error message"""
    print(f"{Colors.ERROR}[✗] {message}{Colors.RESET}")


def print_warning(message: str):
    """Print warning message"""
    print(f"{Colors.WARNING}[!] {message}{Colors.RESET}")


def print_info(message: str):
    """Print info message"""
    print(f"{Colors.INFO}[i] {message}{Colors.RESET}")


def print_banner():
    """Display tool banner"""
    banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════╗
║  {Fore.GREEN}SMHIV - Secret Message Hide In Video{Fore.CYAN}  ║
║  {Fore.YELLOW}Video Steganography Tool v2.0{Fore.CYAN}          ║
║  {Fore.BLUE}Coded by liptoid | Python{Fore.CYAN}             ║
╚══════════════════════════════════════════╝{Colors.RESET}
"""
    print(banner)


# Global temp directories list for cleanup
temp_dirs = []


def signal_handler(sig, frame):
    """Handle interrupt signal"""
    print_warning("\nOperation cancelled by user")
    cleanup_temp_files()
    sys.exit(0)


def cleanup_temp_files():
    """Clean up temporary files"""
    for temp_dir in temp_dirs:
        try:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
        except Exception:
            pass
    temp_dirs.clear()


def hide_data(video_path: str, data: bytes, output_path: str, 
              is_file: bool = False, force: bool = False):
    """
    Hide data in video
    """
    print_info("Starting hide operation...")
    
    # Check if output file exists
    if os.path.exists(output_path) and not force:
        response = input(f"{Colors.WARNING}File {output_path} exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print_warning("Operation cancelled")
            return False
    
    # Create temp directory
    temp_dir = tempfile.mkdtemp(prefix='smhiv_')
    temp_dirs.append(temp_dir)
    
    try:
        # Get video info
        print_info("Analyzing video...")
        video_info = VideoProcessor.get_video_info(video_path)
        
        # Prepare payload
        print_info("Preparing data...")
        payload = StegoEngine.prepare_payload(data, is_file)
        
        # Check capacity
        required_bytes = len(payload)
        available_bytes = video_info['max_bytes']
        
        print_info(f"Data size: {required_bytes:,} bytes")
        print_info(f"Available capacity: {available_bytes:,} bytes")
        
        if required_bytes > available_bytes:
            print_error(f"Data too large! Required: {required_bytes:,} bytes, Available: {available_bytes:,} bytes")
            return False
        
        # Read frames and embed data
        print_info("Embedding data into video...")
        frames = VideoProcessor.read_frames(video_path)
        
        total_frames = video_info['total_frames']
        modified_frames = StegoEngine.embed_data(frames, payload)
        
        # Save frames to temp directory
        print_info("Saving frames...")
        frames_dir = os.path.join(temp_dir, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        
        frame_count = 0
        with tqdm(total=total_frames, desc="Processing frames", 
                 bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt}') as pbar:
            for frame in modified_frames:
                frame_path = os.path.join(frames_dir, f'frame_{frame_count:06d}.png')
                cv2.imwrite(frame_path, frame)
                frame_count += 1
                pbar.update(1)
        
        # Extract audio
        print_info("Extracting audio...")
        audio_path = None
        try:
            audio_path = VideoProcessor.extract_audio(video_path, temp_dir)
        except Exception as e:
            print_warning(f"Could not extract audio: {e}")
        
        # Build final video
        print_info("Building final video...")
        VideoProcessor.build_video(
            frames_dir, output_path, video_info['fps'],
            audio_path=audio_path
        )
        
        print_success(f"Video created successfully: {output_path}")
        return True
        
    except Exception as e:
        print_error(f"Error during hide operation: {e}")
        return False
    finally:
        cleanup_temp_files()


def extract_data(video_path: str, output_path: str, password: str = None):
    """
    Extract data from video
    """
    print_info("Starting extraction operation...")
    
    try:
        # Get video info
        video_info = VideoProcessor.get_video_info(video_path)
        
        # Read frames
        frames = VideoProcessor.read_frames(video_path)
        
        # Extract data
        print_info("Extracting data from video...")
        
        total_frames = video_info['total_frames']
        
        data, is_file = StegoEngine.extract_data(
            frames,
            progress_callback=lambda x: None
        )
        
        if data is None:
            print_error("No hidden data found in video")
            return False
        
        print_success("Data extracted successfully")
        
        # Decrypt if password provided
        if password:
            print_info("Decrypting data...")
            try:
                data = CryptoHandler.decrypt(data, password)
            except Exception as e:
                print_error(f"Decryption failed: Wrong password or corrupted data")
                return False
        
        # Save extracted data
        if is_file:
            with open(output_path, 'wb') as f:
                f.write(data)
            print_success(f"File saved: {output_path}")
        else:
            text = data.decode('utf-8', errors='ignore')
            if output_path:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                print_success(f"Text saved: {output_path}")
            else:
                print_success(f"Extracted text:\n{text}")
        
        return True
        
    except Exception as e:
        print_error(f"Error during extraction: {e}")
        return False


def main():
    """Main function"""
    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Parse arguments
    parser = argparse.ArgumentParser(
        description='SMHIV - Hide text/files inside video',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -v input.mp4 -t "secret message" -p 1234
  %(prog)s -v video.mp4 -f file.pdf -wp
  %(prog)s -v encoded.mp4 -p 1234 -w out.pdf
  %(prog)s -v input.mp4 -t "msg" -o out.mp4 -ff
        """
    )
    
    parser.add_argument('-v', '--video', required=True, help='Video file path')
    parser.add_argument('-t', '--text', help='Text to hide')
    parser.add_argument('-f', '--file', help='File to hide')
    parser.add_argument('-o', '--output', help='Output video path')
    parser.add_argument('-w', '--write', help='Output path for extracted data')
    parser.add_argument('-ff', '--force', action='store_true', help='Force overwrite without confirmation')
    parser.add_argument('-p', '--password', help='Encryption password')
    parser.add_argument('-wp', '--without-password', action='store_true', help='No password')
    
    args = parser.parse_args()
    
    # Display banner
    print_banner()
    
    # Check FFmpeg
    if not VideoProcessor.check_ffmpeg():
        print_error("FFmpeg is not installed. Please install it first:")
        print_info("Linux: sudo apt install ffmpeg")
        print_info("Termux: pkg install ffmpeg")
        return 1
    
    # Validate video
    try:
        VideoProcessor.validate_video(args.video)
    except Exception as e:
        print_error(str(e))
        return 1
    
    # Determine mode
    is_hide_mode = args.text is not None or args.file is not None
    is_extract_mode = args.write is not None
    
    if not is_hide_mode and not is_extract_mode:
        print_error("Must specify hide mode (-t or -f) or extract mode (-w)")
        return 1
    
    if is_hide_mode and is_extract_mode:
        print_error("Cannot combine hide and extract modes")
        return 1
    
    # Hide mode
    if is_hide_mode:
        # Get data
        if args.file:
            try:
                with open(args.file, 'rb') as f:
                    data = f.read()
                is_file = True
                print_info(f"File read: {args.file} ({len(data):,} bytes)")
            except Exception as e:
                print_error(f"Failed to read file: {e}")
                return 1
        else:
            data = args.text.encode('utf-8')
            is_file = False
            preview = args.text[:50] + ('...' if len(args.text) > 50 else '')
            print_info(f"Text to hide: {preview}")
        
        # Get password
        password = None
        if not args.without_password:
            if args.password:
                password = args.password
            else:
                password = getpass("Enter password (or Enter to skip): ")
                if not password:
                    password = None
                    print_info("Hiding without encryption")
        
        # Encrypt data
        if password:
            print_info("Encrypting data...")
            try:
                data = CryptoHandler.encrypt(data, password)
            except Exception as e:
                print_error(f"Encryption failed: {e}")
                return 1
        
        # Determine output path
        if args.output:
            output_path = args.output
        else:
            input_path = Path(args.video)
            output_path = str(input_path.parent / f"{input_path.stem}_encoded{input_path.suffix}")
        
        print_info(f"Output path: {output_path}")
        
        # Execute hide operation
        success = hide_data(args.video, data, output_path, is_file=is_file, force=args.force)
        
        if success:
            print_success("Operation completed successfully!")
            return 0
        else:
            return 1
    
    # Extract mode
    elif is_extract_mode:
        # Get password
        password = None
        if not args.without_password:
            if args.password:
                password = args.password
            else:
                password = getpass("Enter password (or Enter to skip): ")
                if not password:
                    password = None
                    print_info("Extracting without decryption")
        
        # Execute extraction
        success = extract_data(args.video, args.write, password)
        
        if success:
            print_success("Operation completed successfully!")
            return 0
        else:
            return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
