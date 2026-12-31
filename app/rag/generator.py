# app/rag/generator.py

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from app.rag.prompts import SYSTEM_PROMPT


class GroundedGenerator:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_id: str = "Qwen/Qwen2.5-1.5B-Instruct"):
        if getattr(self, "_initialized", False):
            return

        self.model_id = model_id
        print(f"\n[INFO] Loading '{self.model_id}' from HuggingFace cache...")

        device = "cuda" if torch.cuda.is_available() else "cpu"
        torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_id,
            trust_remote_code=True
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            torch_dtype=torch_dtype,
            device_map="auto" if torch.cuda.is_available() else None,
            trust_remote_code=True
        )

        self.pipe = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
        )
        self._initialized = True
        print(f"[INFO] {self.model_id} loaded successfully on {device.upper()}.\n")

    def generate(self, user_content: str, max_tokens: int = 256) -> str:
        """Runs inference with greedy sampling (temperature=0) for strict fidelity."""
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ]

        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )

        outputs = self.pipe(
            prompt,
            max_new_tokens=max_tokens,
            do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id,
            eos_token_id=self.tokenizer.eos_token_id
        )

        generated_text = outputs[0]["generated_text"]

        # Extract only the newly generated tokens
        if "<|im_start|>assistant\n" in generated_text:
            return generated_text.split("<|im_start|>assistant\n")[-1].replace("<|im_end|>", "").strip()

        return generated_text[len(prompt):].strip()