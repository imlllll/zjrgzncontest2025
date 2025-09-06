def build_prompt(chunks, user_query, for_cloud=False):
    prompt = "请根据以下检索信息，结合你自身的知识，生成完整答案。检索信息：\n\n"
    for i, chunk in enumerate(chunks):
        if for_cloud and chunk["privacy_level"] == "private":
            continue
        prompt += f"{i+1}. {chunk['text']} ({chunk['privacy_level']})\n"
    prompt += f"\n用户问题: {user_query}\n"
    prompt += f"\n请务必在答案中尽可能引用信息，如无相关信息，也可基于你掌握的常识进行合理推理。\n\n"
    return prompt
