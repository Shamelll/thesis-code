import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from preprompt import SPELLING_PROMPT

model_name = "utter-project/EuroLLM-9B-Instruct-2512"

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
    # apply_chat_template returns input_ids — also get attention_mask explicitly
    encoding = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,  # returns both input_ids and attention_mask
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


def generate_feedback(user_text: str, max_new_tokens: int = 256) -> str:
    return generate_feedback_with_prompt(SPELLING_PROMPT, user_text, max_new_tokens)