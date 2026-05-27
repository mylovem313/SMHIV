# SMHIV - Secret Message Hide In Video

> Professional Video Steganography Tool - Hide text & files inside video with AES-256-CBC encryption

![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Termux-orange.svg)

---

## 📖 Overview

**SMHIV** (Secret Message Hide In Video) is a powerful command-line tool that allows you to hide text messages and files inside video files using LSB (Least Significant Bit) steganography technique, protected with AES-256-CBC encryption.

---

## ✨ Features

- 🎥 **Video Steganography** - Hide data in video pixel LSB bits
- 🔐 **AES-256-CBC Encryption** - Military-grade encryption with PBKDF2 key derivation
- 📁 **Multiple Formats** - Supports MP4, AVI, MOV, WMV, MKV, M4V, WEBM
- 📝 **Text & File Hiding** - Hide both text messages and binary files
- 🎨 **Colored Output** - Clear color-coded terminal output
- 📊 **Progress Bar** - Visual progress tracking with tqdm
- 🛡️ **Data Integrity** - SHA256 checksum verification
- 🗜️ **Compression** - zlib compression to maximize capacity
- 🧹 **Auto Cleanup** - Automatic temporary file cleanup
- ⚡ **Optimized** - NumPy vectorized operations for speed

---

## 🔧 How It Works

### Hiding Process:
1. Data is compressed using zlib
2. Encrypted with AES-256-CBC (optional)
3. Embedded into LSB of video pixels
4. Video reconstructed with FFmpeg

### Extraction Process:
1. LSB bits extracted from video frames
2. Data reconstructed and verified
3. Decrypted (if password provided)
4. Decompressed and saved

---

## 📦 Installation

### On Linux (Ubuntu/Debian)

```bash
# Update system
sudo apt update

# Install FFmpeg
sudo apt install ffmpeg

# Clone or create project
mkdir smhiv && cd smhiv

# Install Python dependencies
pip install -r requirements.txt