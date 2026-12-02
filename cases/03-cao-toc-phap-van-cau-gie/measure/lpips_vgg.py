"""LPIPS (Zhang và cộng sự 2018), biến thể VGG, chạy được khi máy không tải nổi trọng số từ download.pytorch.org.
Lớp tuyến tính LPIPS v0.1 đi kèm gói pip `lpips` (BSD-2). Thân VGG16 ImageNet lấy từ Hugging Face `timm/vgg16.tv_in1k`
(chính trọng số torchvision, BSD-3), nạp thẳng vào các lát của lpips. Trả về bản đồ khoảng cách theo điểm ảnh để lấy trung bình theo vùng."""
import glob, numpy as np, torch

_M = None


def model():
    global _M
    if _M is None:
        import lpips, torchvision
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file
        m = lpips.LPIPS(net='vgg', pretrained=True, pnet_rand=True, spatial=True, verbose=False)
        feats = torchvision.models.vgg16().features
        sd = load_file(hf_hub_download('timm/vgg16.tv_in1k', 'model.safetensors'))
        feats.load_state_dict({k[len('features.'):]: v for k, v in sd.items() if k.startswith('features.')})
        for sl in (m.net.slice1, m.net.slice2, m.net.slice3, m.net.slice4, m.net.slice5):
            for name, mod in sl.named_children():
                mod.load_state_dict(feats[int(name)].state_dict())
        _M = m.eval()
    return _M


def lpips_map(a_bgr, b_bgr):
    """a, b: ảnh uint8 BGR cùng cỡ. Trả về mảng HxW (càng thấp càng giống; 0 là trùng)."""
    t = lambda x: torch.from_numpy(x[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 127.5 - 1
    with torch.no_grad():
        return model()(t(a_bgr), t(b_bgr))[0, 0].numpy()
