from app.services.accuracy_service import AnswerQualityChecker

def run_tests():
    checker = AnswerQualityChecker()

    # 示例 1：文档相关性很高
    query = "什么是端云协同？"
    docs = [
        "端云协同是指终端设备与云端系统协同工作，发挥各自优势。",
        "这种模式能够提升计算效率与隐私保护能力。"
    ]
    result1 = checker.evaluate(query, docs)
    print("测试1（相关性高）：", result1)

    # 示例 2：文档几乎无关
    query = "什么是端云协同？"
    docs = [
        "天气很好，今天适合出去散步。",
        "我喜欢吃火锅和烧烤。"
    ]
    result2 = checker.evaluate(query, docs)
    print("测试2（相关性低）：", result2)

    # 示例 3：空文档列表
    query = "什么是端云协同？"
    docs = []
    result3 = checker.evaluate(query, docs)
    print("测试3（无文档）：", result3)


if __name__ == "__main__":
    run_tests()