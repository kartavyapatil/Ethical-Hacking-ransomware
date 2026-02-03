# import os
# from cryptography.fernet import Fernet
# from pathlib import Path

# BASE_DIR = Path(__file__).resolve().parent.parent
# TARGET_DIR = BASE_DIR / "test_environment" / "victim_files"
# with open("D:/projects/ethical hacking/ransomware-simulator/secret.key", "rb") as f:
#     key = f.read()

# cipher = Fernet(key)

# def decrypt_files():
#     for root, _, files in os.walk(TARGET_DIR):
#         for file in files:
#             if file.endswith(".locked"):
#                 path = os.path.join(root, file)

#                 with open(path, "rb") as f:
#                     encrypted_data = f.read()

#                 decrypted_data = cipher.decrypt(encrypted_data)

#                 original_file = path.replace(".locked", "")
#                 with open(original_file, "wb") as f:
#                     f.write(decrypted_data)

#                 os.remove(path)

#     print("[+] Files decrypted successfully")

# if __name__ == "__main__":
#     decrypt_files()


import os
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

# --- Configuration ---
# We use pathlib to ensure this works on Windows, Mac, and Linux
BASE_DIR = Path(__file__).resolve().parent.parent
TARGET_DIR = BASE_DIR / "test_environment" / "victim_files"

# In a real attack, the Private Key is NEVER on the victim's machine.
# For this simulation, we read it from the attack folder.
PRIVATE_KEY_PATH = BASE_DIR / "attack" / "private.pem"
ENCRYPTED_KEY_FILE = BASE_DIR / "test_environment" / "session_key.bin.enc"

def load_private_key():
    """Loads the RSA Private Key from the attack folder."""
    try:
        with open(PRIVATE_KEY_PATH, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(),
                password=None 
            )
        return private_key
    except FileNotFoundError:
        print(f"[-] CRITICAL ERROR: Could not find 'private.pem' at {PRIVATE_KEY_PATH}")
        return None

def decrypt_session_key(private_key):
    """Decrypts the AES session key using the RSA Private Key."""
    try:
        with open(ENCRYPTED_KEY_FILE, "rb") as f:
            encrypted_session_key = f.read()

        # Decrypt the session key
        session_key = private_key.decrypt(
            encrypted_session_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return session_key
    except FileNotFoundError:
        print("[-] Error: Encrypted session key file not found.")
        return None
    except Exception as e:
        print(f"[-] Error decrypting session key: {e}")
        return None

def decrypt_files():
    print("[*] Starting Decryption Process...")

    # 1. Load the Master Private Key
    private_key = load_private_key()
    if not private_key:
        return

    # 2. Recover the Session Key
    session_key = decrypt_session_key(private_key)
    if not session_key:
        print("[-] Cannot proceed without session key.")
        return

    print("[+] Session Key recovered successfully!")
    cipher = Fernet(session_key)

    # 3. Walk through files and decrypt them
    files_decrypted = 0
    for root, _, files in os.walk(TARGET_DIR):
        for file in files:
            if file.endswith(".locked"):
                file_path = os.path.join(root, file)
                
                try:
                    # Read the encrypted data
                    with open(file_path, "rb") as f:
                        encrypted_data = f.read()

                    # Decrypt the data
                    decrypted_data = cipher.decrypt(encrypted_data)

                    # Restore original filename (remove .locked)
                    original_path = file_path[:-7] # Removes last 7 chars (.locked)
                    
                    with open(original_path, "wb") as f:
                        f.write(decrypted_data)

                    # Delete the locked file
                    os.remove(file_path)
                    
                    print(f"    Restored: {file} -> {os.path.basename(original_path)}")
                    files_decrypted += 1
                    
                except Exception as e:
                    print(f"    [-] Failed to decrypt {file}: {e}")

    print(f"\n[+] Decryption Complete. {files_decrypted} files recovered.")
    
    # Optional: Clean up the ransom note
    ransom_note = TARGET_DIR / "RANSOM_NOTE.txt"
    if ransom_note.exists():
        os.remove(ransom_note)
        print("[+] Ransom note removed.")

if __name__ == "__main__":
    decrypt_files()