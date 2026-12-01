import modal

app = modal.App("sample-render")
image = modal.Image.debian_slim().pip_install("pillow")


@app.function(image=image, gpu="A10G", secrets=[modal.Secret.from_name("sample-render")])
@modal.fastapi_endpoint(method="POST")
def render(item: dict):
    return {"ok": True, "size": len(item.get("prompt", ""))}
