"""자료 잠그기. 서버 없이 코드 가진 사람만 열게 한다.
  build.py: 공개키로 자료를 암호화(비밀 값이 저장소에 없어도 됨)
  새 코드 만들기: python lock.py 코드파일.txt [남길 코드 파일]  -> site/keys.json 과 lock.pem 을 새로 쓴다. 코드파일은 저장소에 올리지 말 것
열쇠(개인키)는 코드마다 따로 잠가 site/keys.json 에 둔다. 코드를 하나 빼려면 남길 코드로 새로 만들어 이전 열쇠를 못 쓰게 한다."""
import base64, gzip, hashlib, json, os, secrets, sys
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = Path(__file__).parent
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"           # 헷갈리는 0·O·1·I·L 뺌
ITER = 2_000_000                                      # 일부러 느리게 해서 코드를 마구 넣어 보기 어렵게
b64 = lambda b: base64.b64encode(b).decode()


def new_codes(n=10):
    out = set()
    while len(out) < n:
        c = "".join(secrets.choice(LETTERS) for _ in range(6))
        if any(x.isdigit() for x in c) and any(x.isalpha() for x in c):
            out.add(c)
    return sorted(out)


def make(codes):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    der = key.private_bytes(ser.Encoding.DER, ser.PrivateFormat.PKCS8, ser.NoEncryption())
    salt, wraps = os.urandom(16), []
    for c in codes:
        iv = os.urandom(12)
        wraps.append({"iv": b64(iv), "d": b64(AESGCM(hashlib.pbkdf2_hmac("sha256", c.encode(), salt, ITER)).encrypt(iv, der, None))})
    secrets.SystemRandom().shuffle(wraps)
    return key.public_key().public_bytes(ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo), {"salt": b64(salt), "iter": ITER, "w": wraps}


def seal(obj, pem=None):
    pub = ser.load_pem_public_key(pem or (HERE / "lock.pem").read_bytes())
    k, iv = AESGCM.generate_key(256), os.urandom(12)
    raw = gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
    wrapped = pub.encrypt(k, padding.OAEP(padding.MGF1(hashes.SHA256()), hashes.SHA256(), None))
    return {"k": b64(wrapped), "iv": b64(iv), "d": b64(AESGCM(k).encrypt(iv, raw, None))}


if __name__ == "__main__":
    codes = Path(sys.argv[2]).read_text().split() if len(sys.argv) > 2 else new_codes()
    pem, keys = make(codes)
    Path(sys.argv[1]).write_text("\n".join(codes) + "\n")
    (HERE / "lock.pem").write_bytes(pem)
    (HERE / "site" / "keys.json").write_text(json.dumps(keys))
    print(f"코드 {len(codes)}개로 새로 잠갔어요")
