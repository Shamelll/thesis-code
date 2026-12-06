import os
import threading

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# The only place the model is chosen. Set PLANPAL_MODEL to switch, e.g.:
#   Qwen/Qwen2.5-7B-Instruct
#   meta-llama/Llama-3.1-8B-Instruct
#   utter-project/EuroLLM-9B-Instruct-2512
MODEL_NAME = os.getenv("PLANPAL_MODEL", "Qwen/Qwen2.5-7B-Instruct")

tokenizer = None
model = None

# One generation at a time so parallel requests don't fight over the GPU
_lock = threading.Lock()


def _is_eurollm() -> bool:
    return "eurollm" in MODEL_NAME.lower()


def load_model() -> None:
    global tokenizer, model
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        dtype=torch.float16,
        device_map="auto",
    )
    model.eval()


def _messages(system_prompt: str, user_text: str) -> list:
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_text},
    ]


@torch.inference_mode()
def _generate_default(system_prompt: str, user_text: str, max_new_tokens: int) -> str:
    """Llama and Qwen."""
    text = tokenizer.apply_chat_template(
        _messages(system_prompt, user_text),
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tokenizer([text], return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    out = model.generate(**inputs, max_new_tokens=max_new_tokens)
    gen_ids = out[0, inputs["input_ids"].shape[1]:]
    return tokenizer.decode(gen_ids, skip_special_tokens=True).strip()


@torch.inference_mode()
def _generate_eurollm(system_prompt: str, user_text: str, max_new_tokens: int) -> str:
    """EuroLLM needs the attention mask passed explicitly, and greedy decoding."""
    encoding = tokenizer.apply_chat_template(
        _messages(system_prompt, user_text),
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
    )
    input_ids = encoding["input_ids"].to(model.device)
    attention_mask = encoding["attention_mask"].to(model.device)

    outputs = model.generate(
        input_ids,
        attention_mask=attention_mask,
        pad_token_id=tokenizer.pad_token_id,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        repetition_penalty=1.05,
    )
    gen_ids = outputs[0, input_ids.shape[1]:]
    return tokenizer.decode(gen_ids, skip_special_tokens=True).strip()


def run_prompt(system_prompt: str, user_text: str, max_new_tokens: int = 256) -> str:
    """Runs one system prompt against one section's text."""
    if model is None:
        raise RuntimeError("The model has not been loaded.")

    generate = _generate_eurollm if _is_eurollm() else _generate_default
    with _lock:
        return generate(system_prompt, user_text, max_new_tokens)


def check_missing_litteraturlista(found_sections: list) -> str:
    """Rule-based check, no AI needed to detect a missing literature list."""
    if "Kurslitteratur och övriga läromedel" not in found_sections:
        return "Kurslitteratur och övriga läromedel saknas."
    return "Inga fel hittades."
