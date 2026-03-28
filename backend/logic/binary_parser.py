import struct
from datetime import datetime, timezone

SPECIES_LOOKUP = {
    0: "Strix aluco",
    1: "Turdus migratorius",
    2: "Cyanocitta cristata",
    3: "Cardinalis cardinalis",
    4: "Zenaida macroura",
    5: "Melospiza melodia",
    6: "Poecile atricapillus",
    7: "Sitta carolinensis",
    8: "Spinus tristis",
    9: "Setophaga ruticilla",
    10: "Vireo olivaceus",
}

def parse_binary_payload(blob: bytes):
    if len(blob) != 22:
        raise ValueError(f"Expected 22 bytes, got {len(blob)}")
    
    # >4s I H B f f B b x
    # >: big-endian
    # 4s: device_id (4 bytes)
    # I: timestamp (4 bytes)
    # H: species_idx (2 bytes)
    # B: confidence (1 byte, 0-100)
    # f: lat (4 bytes)
    # f: lng (4 bytes)
    # B: battery (1 byte)
    # b: temp (1 byte)
    # x: pad byte (1 byte)
    
    unpacked = struct.unpack('>4s I H B f f B b x', blob)
    device_id_bytes, ts, species_idx, conf, lat, lng, bat, temp = unpacked
    
    device_id = device_id_bytes.decode('utf-8', errors='ignore').strip('\x00')
    species = SPECIES_LOOKUP.get(species_idx, "Unknown")
    confidence = conf / 100.0
    timestamp = datetime.fromtimestamp(ts, tz=timezone.utc)
    
    return {
        "device_id": device_id,
        "timestamp": timestamp,
        "species": species,
        "confidence": confidence,
        "latitude": float(lat),
        "longitude": float(lng),
        "battery_pct": int(bat),
        "temp_c": int(temp)
    }
