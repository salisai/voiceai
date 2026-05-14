"""
LLM wrapper — Qwen/Qwen2.5-0.5B-Instruct
Streams tokens using transformers TextIteratorStreamer.
4-bit quantization keeps memory under 1 GB.
"""

import asyncio
import logging
import threading
from typing import AsyncGenerator

from transformers import AutoTokenizer, AutoModelForCausalLM, TextIteratorStreamer, BitsAndBytesConfig
import torch

log = logging.getLogger("llm")

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
MAX_NEW_TOKENS = 256
TEMPERATURE = 0.7


class LLMModel:
    def __init__(self):
        log.info(f"Loading {MODEL_ID} (4-bit quantized)...")

        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            quantization_config=quantization_config,
            device_map="auto",
            torch_dtype=torch.float16,
        )
        self.model.eval()
        log.info("LLM ready")

    async def stream(self, history: list, system_prompt: str) -> AsyncGenerator[str, None]:
        """
        Yields tokens as they are generated.
        Runs model inference in a thread so it doesn't block the event loop.
        """
        messages = [{"role": "system", "content": system_prompt}] + history

        text = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)

        streamer = TextIteratorStreamer(
            self.tokenizer,
            skip_prompt=True,
            skip_special_tokens=True,
        )

        generate_kwargs = {
            **inputs,
            "streamer": streamer,
            "max_new_tokens": MAX_NEW_TOKENS,
            "temperature": TEMPERATURE,
            "do_sample": True,
            "repetition_penalty": 1.1,
        }

        # Run generation in a background thread
        thread = threading.Thread(target=self.model.generate, kwargs=generate_kwargs)
        thread.start()

        # Yield tokens as they arrive from the streamer
        loop = asyncio.get_event_loop()
        for token in streamer:
            yield token
            await asyncio.sleep(0)  # yield control back to event loop

        thread.join()
