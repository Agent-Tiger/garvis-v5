import re

from pipecat.processors.frame_processor import FrameProcessor
from pipecat.frames.frames import Frame, TextFrame


# Matches: **bold**, *italic*, __bold__, _italic_, # headers, `code`, ~~strike~~
# and leading list markers (-, *, +) followed by a space.
_MARKDOWN_RE = re.compile(
    r"(\*{1,2}|_{1,2}|~~|`+)"   # inline emphasis / code delimiters
    r"|^#{1,6}\s+"               # ATX headings at start of line
    r"|^[-*+]\s+",               # unordered list markers at start of line
    re.MULTILINE,
)


def _strip_markdown(text: str) -> str:
    return _MARKDOWN_RE.sub("", text).strip()


class MarkdownStripProcessor(FrameProcessor):
    """Strip markdown formatting characters from TextFrames before TTS.

    Removes bold (**), italic (*), headers (#), inline code (`), strikethrough
    (~~), and unordered-list markers (-, *, +) so that Cartesia never reads raw
    markdown syntax aloud.
    """

    async def process_frame(self, frame: Frame, direction) -> None:
        if isinstance(frame, TextFrame):
            cleaned = _strip_markdown(frame.text)
            await self.push_frame(TextFrame(text=cleaned), direction)
        else:
            await self.push_frame(frame, direction)
