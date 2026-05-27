"""
LSB Steganography Engine
"""

import struct
import zlib
import hashlib
import numpy as np


class StegoEngine:
    """Data hiding and extraction engine"""
    
    SIGNATURE = b'SMHIV'  # 5 bytes
    VERSION = b'\x02'     # 1 byte
    END_MARKER = b'\x00\x00\xFF\xFF\x00\x00'  # 6 bytes
    
    FLAG_FILE = 0x01  # File flag bit
    
    @staticmethod
    def prepare_payload(data: bytes, is_file: bool = False) -> bytes:
        """
        Prepare payload for hiding
        Format: SIGNATURE + VERSION + LENGTH(4) + FLAGS(1) + CHECKSUM(4) + COMPRESSED_DATA + END_MARKER
        """
        # Compress data
        compressed_data = zlib.compress(data, level=9)
        
        # Calculate checksum
        checksum = hashlib.sha256(data).digest()[:4]
        
        # Build payload
        length = len(compressed_data)
        flags = StegoEngine.FLAG_FILE if is_file else 0x00
        
        payload = (
            StegoEngine.SIGNATURE +
            StegoEngine.VERSION +
            struct.pack('>I', length) +
            struct.pack('B', flags) +
            checksum +
            compressed_data +
            StegoEngine.END_MARKER
        )
        
        return payload
    
    @staticmethod
    def embed_data(frames_generator, payload: bytes, progress_callback=None):
        """
        Hide data in LSB of pixels using NumPy vectorization
        """
        # Convert payload to bits
        payload_bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8))
        total_bits = len(payload_bits)
        bit_index = 0
        
        frame_idx = 0
        for frame in frames_generator:
            if bit_index >= total_bits:
                yield frame
                frame_idx += 1
                continue
            
            # Create modifiable copy
            modified_frame = frame.copy()
            h, w, c = modified_frame.shape
            
            # Available pixels in this frame
            available_pixels = h * w * c
            remaining_bits = total_bits - bit_index
            bits_to_embed = min(remaining_bits, available_pixels)
            
            if bits_to_embed > 0:
                # Extract required bits
                bits_chunk = payload_bits[bit_index:bit_index + bits_to_embed]
                
                # Reshape frame to 1D array
                flat_frame = modified_frame.reshape(-1)
                
                # Pad bits_chunk if shorter
                if len(bits_chunk) < len(flat_frame):
                    padding = np.zeros(len(flat_frame) - len(bits_chunk), dtype=np.uint8)
                    bits_chunk = np.concatenate([bits_chunk, padding])
                
                # Clear LSB and insert new bits
                flat_frame = (flat_frame & 0xFE) | bits_chunk[:len(flat_frame)]
                
                # Reshape back
                modified_frame = flat_frame.reshape(h, w, c)
                
                bit_index += bits_to_embed
            
            if progress_callback:
                progress_callback(frame_idx)
            
            frame_idx += 1
            yield modified_frame
    
    @staticmethod
    def extract_data(frames_generator, progress_callback=None):
        """
        Extract hidden data from LSB of pixels
        """
        all_bits = []
        signature_found = False
        payload_data = bytearray()
        frame_idx = 0
        
        for frame in frames_generator:
            # Extract LSB from each pixel
            lsb_bits = frame.reshape(-1) & 1
            all_bits.extend(lsb_bits.tolist())
            
            # Try to extract data when enough bits accumulated
            while len(all_bits) >= 8:
                # Convert bits to byte
                byte = 0
                for i in range(8):
                    byte = (byte << 1) | all_bits.pop(0)
                payload_data.append(byte)
                
                # Search for signature
                if not signature_found and len(payload_data) >= len(StegoEngine.SIGNATURE):
                    data_bytes = bytes(payload_data)
                    sig_pos = data_bytes.find(StegoEngine.SIGNATURE)
                    
                    if sig_pos != -1:
                        # Remove data before signature
                        del payload_data[:sig_pos + len(StegoEngine.SIGNATURE)]
                        signature_found = True
                
                # If signature found, try to parse data
                if signature_found and len(payload_data) >= 6:
                    try:
                        version = payload_data[0]
                        data_length = struct.unpack('>I', bytes(payload_data[1:5]))[0]
                        flags = payload_data[5]
                        
                        # Check if enough data available
                        total_needed = 1 + 4 + 1 + 4 + data_length + len(StegoEngine.END_MARKER)
                        
                        if len(payload_data) >= total_needed:
                            # Extract checksum and data
                            checksum = bytes(payload_data[6:10])
                            compressed_data = bytes(payload_data[10:10 + data_length])
                            end_marker = bytes(payload_data[10 + data_length:10 + data_length + 6])
                            
                            # Verify end marker
                            if end_marker == StegoEngine.END_MARKER:
                                # Decompress data
                                try:
                                    data = zlib.decompress(compressed_data)
                                    
                                    # Verify checksum
                                    calculated_checksum = hashlib.sha256(data).digest()[:4]
                                    if checksum == calculated_checksum:
                                        is_file = bool(flags & StegoEngine.FLAG_FILE)
                                        return data, is_file
                                except zlib.error:
                                    pass
                            
                            # If failed, remove processed data and continue
                            del payload_data[:10 + data_length + 6]
                            signature_found = False
                    except (struct.error, IndexError):
                        pass
            
            if progress_callback:
                progress_callback(frame_idx)
            
            frame_idx += 1
            
            # Limit accumulated data to prevent memory overflow
            if len(payload_data) > 10_000_000:  # 10MB
                return None, False
        
        return None, False
