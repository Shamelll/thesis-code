import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from preprompt import SPELLING_PROMPT

# Switch model name here to test a different model
# "Qwen/Qwen2.5-7B-Instruct"
# "meta-llama/Meta-Llama-3-8B-Instruct"
model_name = "Qwen/Qwen2.5-7B-Instruct"

tokenizer = None
model = None


def load_model():
    global tokenizer, model
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        dtype=torch.float16,
        device_map="auto",
    )
    model.eval()


@torch.inference_mode()
def generate_feedback_with_prompt(system_prompt: str, user_text: str, max_new_tokens: int = 256) -> str:

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_text},
    ]
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tokenizer([text], return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    out = model.generate(**inputs, max_new_tokens=max_new_tokens)
    gen_ids = out[0, inputs["input_ids"].shape[1]:]
    return tokenizer.decode(gen_ids, skip_special_tokens=True)


# Keep backwards-compatible wrapper using the spelling prompt
def generate_feedback(user_text: str, max_new_tokens: int = 256) -> str:
    return generate_feedback_with_prompt(SPELLING_PROMPT, user_text, max_new_tokens)