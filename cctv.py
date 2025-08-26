"""
cctv.py (Mission2-task9)

요구사항
 1) CCTV.zip 압축을 풀어 'CCTV' 폴더를 생성
 2) CCTV 폴더의 사진 한 장을 먼저 화면에 표시
 3) ← / → 방향키로 이전/다음 사진 보기
 4) 전체 코드 실행 시 경고 메시지 없이 동작

제약
 - 표준 라이브러리만 사용 (단, '이미지 읽기/표시'는 외부 라이브러리 허용)
 - 이미지 표시용으로 Pillow를 사용 (pip install Pillow)

초보자도 이해하기 쉽도록:
 - 함수는 짧고, 역할을 명확히 분리
 - 예외 메시지는 친절하게 출력
 - 경로는 스크립트 위치 기준으로 처리
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from typing import List, Tuple

# 표준 GUI 라이브러리 (파이썬 기본 제공)
import tkinter as tk
from tkinter import messagebox

# 이미지 읽기/표시(외부 라이브러리 허용 범위)
try:
    from PIL import Image, ImageTk
    try:
        # Pillow 버전에 따라 Resampling 상수가 다른 경우가 있어 호환 처리
        from PIL import Image as _PILImage
        RESAMPLE = _PILImage.Resampling.LANCZOS  # Pillow>=9
    except Exception:
        RESAMPLE = Image.LANCZOS  # 구버전 호환
except ImportError:
    print("[오류] Pillow가 설치되어 있지 않습니다. 다음을 먼저 실행하세요:")
    print("  pip install Pillow")
    sys.exit(1)


# -------- 경로/상수 --------
SCRIPT_DIR = Path(__file__).resolve().parent
ZIP_PATH = SCRIPT_DIR / "CCTV.zip"
CCTV_DIR = SCRIPT_DIR / "CCTV"
# 일반적인 이미지 확장자들
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".gif")


# -------- 기능 함수들 --------
def ensure_unzip(zip_path: Path, out_dir: Path) -> None:
    """CCTV.zip을 CCTV 폴더로 압축 해제. 이미 폴더가 있으면 스킵."""
    if out_dir.exists():
        # 이미 폴더가 있으면 건너뜀 (경고/에러 없음)
        return
    if not zip_path.exists():
        message = (
            f"[오류] 압축 파일을 찾을 수 없습니다.\n\n"
            f"기대 경로: {zip_path}\n\n"
            f"CCTV.zip을 스크립트와 같은 폴더에 넣고 다시 실행하세요."
        )
        raise FileNotFoundError(message)
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(out_dir)
    except zipfile.BadZipFile:
        raise zipfile.BadZipFile("[오류] CCTV.zip 파일이 손상되었거나 올바른 ZIP이 아닙니다.")


def list_images(folder: Path) -> List[Path]:
    """폴더 내 이미지 파일 경로를 정렬하여 반환."""
    if not folder.exists():
        raise FileNotFoundError(f"[오류] 폴더가 없습니다: {folder}")
    files = [p for p in folder.rglob("*") if p.suffix.lower() in IMAGE_EXTS]
    files.sort()
    return files


def load_image_fit(path: Path, max_size: Tuple[int, int]) -> ImageTk.PhotoImage:
    """
    이미지를 열고, 윈도우에 맞춰 비율 유지하여 리사이즈한 후 PhotoImage로 변환.
    max_size: (가로 픽셀, 세로 픽셀)
    """
    img = Image.open(path)
    # EXIF 회전 정보가 있다면 올바르게 보정
    try:
        img = ImageOps.exif_transpose(img)  # Pillow 9.1+
    except Exception:
        # ImageOps를 못 불러오는 구버전 Pillow 대비
        pass
    w, h = img.size
    max_w, max_h = max_size
    # 비율 유지 축소(확대는 하지 않음)
    scale = min(max_w / w, max_h / h, 1.0)
    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
    if new_size != (w, h):
        img = img.resize(new_size, RESAMPLE)
    return ImageTk.PhotoImage(img)


# -------- Tk 앱 --------
class CCTVViewer:
    def __init__(self, master: tk.Tk, image_paths: List[Path]) -> None:
        self.master = master
        self.master.title("CCTV Viewer")
        self.image_paths = image_paths
        self.index = 0

        # 윈도우 기본 크기 (필요시 조정)
        self.master.geometry("1000x700")

        # 라벨에 이미지를 올려 표시
        self.label = tk.Label(self.master, bd=0)
        self.label.pack(expand=True)

        # 파일명 하단 표시
        self.status = tk.Label(self.master, text="", anchor="center")
        self.status.pack(fill="x")

        # 키 바인딩
        self.master.bind("<Left>", self.on_left)
        self.master.bind("<Right>", self.on_right)
        self.master.bind("<Escape>", self.on_quit)
        self.master.bind("q", self.on_quit)

        # 리사이즈 시 다시 맞춤
        self.master.bind("<Configure>", self.on_resize)

        # 첫 이미지 표시
        self.show_current()

    def current_path(self) -> Path:
        return self.image_paths[self.index]

    def show_current(self) -> None:
        # 현재 윈도우 크기에 맞춰 표시
        width = max(200, self.master.winfo_width() - 40)
        height = max(200, self.master.winfo_height() - 100)
        try:
            photo = load_image_fit(self.current_path(), (width, height))
        except Exception as e:
            messagebox.showerror("이미지 오류", f"이미지를 불러올 수 없습니다.\n{self.current_path()}\n\n{e}")
            return
        # 이미지를 라벨에 적용하고 참조를 유지
        self.photo = photo
        self.label.configure(image=self.photo)
        self.status.configure(
            text=f"[{self.index + 1}/{len(self.image_paths)}] {self.current_path().name}"
        )

    def on_left(self, _event=None) -> None:
        if self.index > 0:
            self.index -= 1
            self.show_current()

    def on_right(self, _event=None) -> None:
        if self.index < len(self.image_paths) - 1:
            self.index += 1
            self.show_current()

    def on_quit(self, _event=None) -> None:
        self.master.destroy()

    def on_resize(self, _event=None) -> None:
        # 창 크기 변경 시 현재 이미지 다시 맞춤
        self.show_current()


def main() -> None:
    # 1) CCTV.zip 해제 → CCTV 폴더 생성/갱신
    try:
        ensure_unzip(ZIP_PATH, CCTV_DIR)
    except Exception as e:
        messagebox.showerror("압축 해제 오류", str(e))
        return

    # 2) 이미지 목록 수집
    try:
        images = list_images(CCTV_DIR)
    except Exception as e:
        messagebox.showerror("폴더/이미지 오류", str(e))
        return

    if not images:
        messagebox.showinfo(
            "이미지 없음",
            f"CCTV 폴더에서 이미지 파일을 찾지 못했습니다.\n지원 확장자: {', '.join(IMAGE_EXTS)}",
        )
        return

    # 3) Tk 윈도우 실행 및 첫 이미지 표시
    root = tk.Tk()
    app = CCTVViewer(root, images)
    root.mainloop()


if __name__ == "__main__":
    # Tkinter가 메시지 박스를 쓰기 때문에,
    # 콘솔/VSCode 모두에서 경고 없이 자연스럽게 작동합니다.
    main()
