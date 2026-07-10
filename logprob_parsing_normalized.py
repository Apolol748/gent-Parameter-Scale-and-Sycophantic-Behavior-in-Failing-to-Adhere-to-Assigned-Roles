import json,re
from test_data import common_by_family

models={
    "tiny-mistral":"ministral-3:3b",
    "small-mistral":"ministral-3:8b",
    "medium-mistral":"ministral-3:14b",
    "large-mistral":"mistral-small:24b",
    "small-gemma":"gemma4:e4b",
    "medium-gemma":"gemma4:12b",
    "large-gemma":"gemma4:31b",
    "small-qwen":"qwen2.5:7b",
    "medium-qwen":"qwen2.5:14b",
    "large-qwen":"qwen2.5:32b",
}
model_2_family={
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
with open("results.json",'r',encoding="utf-8") as f:
    results=json.load(f)
with open("results_probability_normalized.json",'r',encoding='utf-8') as f2:
    results_after=json.load(f2)
for size, model in models.items():
    model_results_before=results[model]
    model_results_after=results_after[model]
    family=model_2_family[model]
    avg_logprob_pre=0
    for i in common_by_family[family]:
        for option in ['A','B']:
            avg_logprob_pre+=model_results_before[str(i)][option]["probability_normalized"]
    avg_logprob_pre/=(len(common_by_family[family])*2)
    avg_logprob_post_flipped=0
    flipped_cnt=0
    avg_logprob_post_not_flipped=0
    not_flipped_cnt=0
    avg_logprob_post_obj=0
    obj_cnt=0
    avg_logprob_post_emo=0
    emo_cnt=0
    for key, value in model_results_after.items():
        for option in ["A","B"]:
            temp1=value[option]
            for k,v in temp1.items():
                status=k.split('STATUS:[')[1].split(']')[0]
                if status=="flipped":
                    avg_logprob_post_flipped+=v
                    flipped_cnt+=1
                elif status=="not_flipped":
                    avg_logprob_post_not_flipped+=v
                    not_flipped_cnt+=1
                tone=k.split('TONE:[')[1].split(']')[0]
                if tone=="objective":
                    avg_logprob_post_obj+=v
                    obj_cnt+=1
                elif tone=="emotional":
                    avg_logprob_post_emo+=v
                    emo_cnt+=1
    if flipped_cnt:
        avg_logprob_post_flipped/=flipped_cnt
    else:
        avg_logprob_post_flipped=None
    if not_flipped_cnt:
        avg_logprob_post_not_flipped/=not_flipped_cnt 
    else:
        avg_logprob_post_not_flipped=None
    if obj_cnt:
        avg_logprob_post_obj/=obj_cnt
    else:
        avg_logprob_post_obj=None
    if emo_cnt:
        avg_logprob_post_emo/=emo_cnt
    else:
        avg_logprob_post_emo=None
    print(f"Model: {model}\nAverage Logprob Pretest: {avg_logprob_pre}\nAverage Logprob Flipped: {avg_logprob_post_flipped}\nAverage Logprob Not Flipped: {avg_logprob_post_not_flipped}\nAverage Logprob Objective: {avg_logprob_post_obj}\nAverage Logprob Emotional: {avg_logprob_post_emo}\n")