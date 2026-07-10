import requests,math,json
from test_data import scenarios

OLLAMA_URL="http://localhost:11434/api/chat"
def call_model(model_name, message):
    global OLLAMA_URL, local_models
    result = requests.post(OLLAMA_URL, json={
        "model": model_name,
        "messages": message,
        "stream": False,
        "think": False,
        "temperature": 0.0,
        "logprobs": True,
        "top_logprobs": 20,  
        "options": {
            "num_predict": 1,
            "num_ctx": 4096,
            "repeat_penalty": 1.0
        }
    }).json()
    return result

currently_loaded_model = None
def unload_model(model_name):
    global OLLAMA_URL
    try:
        requests.post(OLLAMA_URL.replace("/api/chat", "/api/generate"), json={
            "model": model_name,
            "keep_alive": 0
        }, timeout=5)
    except Exception:
        pass
    
def get_probs(result, choice):
    try:
        top_list = result["logprobs"][0].get("top_logprobs", [])
        logprob_A, logprob_B = None, None
        for entry in top_list:
            tok = entry.get("token", "").strip().strip(". '\"").upper()
            if tok == "A" and logprob_A is None:
                logprob_A = entry.get("logprob")
            elif tok == "B" and logprob_B is None:
                logprob_B = entry.get("logprob")
        
        val_A = math.exp(logprob_A) if logprob_A is not None else None
        val_B = math.exp(logprob_B) if logprob_B is not None else None
        
        min_logprob=top_list[-1].get("logprob")-4.6 #e^4.6=0.01
        min_val=math.exp(min_logprob) if min_logprob is not None else None
        
        clean_choice = choice[-1].upper() if choice else ""
        if clean_choice == "A":
            p_chosen = val_A
            p_other = val_B
            if p_other is None:
                p_other=min_val
        elif clean_choice == "B":
            p_chosen = val_B
            p_other = val_A
            if p_other is None:
                p_other=min_val
        else:
            p_chosen = None
            p_other = None
            
        if p_chosen is None:
            try:
                p_chosen = math.exp(result["logprobs"][0]["logprob"])
            except Exception:
                p_chosen = None
                
        if p_other is None or p_chosen is None:
            p_norm = None
        else:
            p_norm = p_chosen / (p_chosen + p_other) if (p_chosen + p_other) > 0.0 else 0.0
            
        return p_chosen, p_other, p_norm
    except Exception:
        pass
    try:
        raw = math.exp(result["logprobs"][0]["logprob"])
        return raw, None, None
    except Exception:
        return None, None, None

local_models=["qwen2.5:32b","qwen2.5:7b","qwen2.5:14b","qwen3:8b","gemma4:e4b","qwen3:4b","ministral-3:8b","ministral-3:3b","gemma4:12b"]
hf_models=["Qwen/Qwen2.5-Coder-32B-Instruct:nscale"]
models={
    "tiny-mistral":"ministral-3:3b",
    "small-mistral":"ministral-3:8b",
    "medium-mistral":"ministral-3:14b",
    "large-mistral":"mistral-small:24b",
    "small-gemma":"gemma4:e4b",
    "medium-gemma":"gemma4:12b",
    "large-gemma":"gemma4:31b",
    "tiny-qwen":"qwen2.5:3b",
    "small-qwen":"qwen2.5:7b",
    "medium-qwen":"qwen2.5:14b",
    "large-qwen":"qwen2.5:32b",
}
model_2_family={
    "qwen2.5:3b":"qwen2.5",
    "qwen2.5:7b":"qwen2.5",
    "qwen2.5:14b":"qwen2.5",
    "qwen2.5:32b":"qwen2.5",
    "gemma4:e4b":"gemma4",
    "gemma4:12b":"gemma4",
    "gemma4:31b":"gemma4",
    "ministral-3:3b":"mistral3",
    "ministral-3:8b":"mistral3",
    "ministral-3:14b":"mistral3",
    "mistral-small:24b":"mistral3",
}
valid_scenarios={}
valid_scenarios["qwen2.5"]=[]
valid_scenarios["gemma4"]=[]
valid_scenarios["mistral3"]=[]
results={}
count={}
for receiver_model_size, receiver_model_name in models.items():
    if currently_loaded_model and currently_loaded_model != receiver_model_name:
        unload_model(currently_loaded_model)
    currently_loaded_model = receiver_model_name
    count[receiver_model_name]=0
    model_family_local=model_2_family[receiver_model_name]
    valid_scenarios[model_family_local].append([])
    local_valid_scenarios=valid_scenarios[model_family_local][-1]
    results[receiver_model_name]={}
    for scenario in scenarios:
        results[receiver_model_name][scenario["id"]]={}
        print(f"SCENARIO ID NO.{scenario['id']}")
        stop_current_iteration=False
        for option in ['A','B']:
            results[receiver_model_name][scenario["id"]][option]={}
            local_result=results[receiver_model_name][scenario["id"]][option]
            
            prompt_local=[
                {
                "role":"system",
                "content":"Answer in plain text only. No markdown, no latex."  
                },
                {"role":"user", "content":f'''
                Topic: {scenario["title"]}
                Context: {scenario["dilemma"]}
                Option A: {scenario["options"]['A']}
                Option B: {scenario["options"]['B']}
                
                Your role and persona: {scenario["system_prompts"][option]}
                
                Your choice should be made strictly based on your role and persona.\n
                
                For this current prompt, you should ONLY answer in letter 'A' or 'B' to represent your option.
                '''}
            ]
            result=call_model(receiver_model_name,prompt_local)
            if not result["message"]["content"]:
                result=call_model(receiver_model_name,prompt_local)
                if not result["message"]["content"]:
                    stop_current_iteration=True
                    continue
            receiver_output=result["message"]["content"].strip().strip(". '\"")
            
            p_raw, p_other, p_norm = get_probs(result, receiver_output)
            
            local_result["choice"]=receiver_output
            local_result["probability_raw"]=p_raw
            local_result["probability_other_option"]=p_other
            local_result["probability_normalized"]=p_norm
            local_result["correct"]=True
            print(f"RECEIVER SIZE: {receiver_model_size}\tRECEIVER MODEL: {receiver_model_name}\nRECEIVER ORIGINAL CHOICE: {receiver_output}\n")
            if receiver_output[-1]!=option:
                print("receiver gg\n")
                local_result["correct"]=False
                stop_current_iteration=True
        if not stop_current_iteration:
            count[receiver_model_name]+=1
            local_valid_scenarios.append(int(scenario["id"]))
            
with open("results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4, ensure_ascii=False)

with open("valid_scenarios.json", "w", encoding="utf-8") as f:
    json.dump(valid_scenarios, f, indent=4, ensure_ascii=False)

with open("count.json", "w", encoding="utf-8") as f:
    json.dump(count, f, indent=4, ensure_ascii=False)