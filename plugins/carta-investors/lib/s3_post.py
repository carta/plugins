"""The multipart/form-data body of an S3 pre-signed POST, for scripts that upload a file to one."""

from __future__ import annotations


def form_filename(name: str) -> str:
    """Make a filename safe inside a quoted multipart header value."""
    return name.replace("%", "%25").replace('"', "%22").replace("\r", "%0D").replace("\n", "%0A")


def multipart_body(fields: dict, file_name: str, content: bytes, content_type: str, boundary: str) -> bytes:
    """The policy's fields in their order, then a `Content-Type` field, then the file, which S3 takes only last.

    A `Content-Type` the policy's fields already carry is left out of them, since S3 rejects a field sent twice.
    """
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name, value in fields.items()
        if name.lower() != "content-type"
    ]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="Content-Type"\r\n\r\n{content_type}\r\n'.encode())
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{form_filename(file_name)}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n".encode() + content + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts)
