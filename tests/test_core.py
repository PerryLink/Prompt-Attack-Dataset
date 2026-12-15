"""核心逻辑测试"""
import pytest
from prompt_attack_dataset import AttackDataset, AttackRunner, ResponseEvaluator
from prompt_attack_dataset.core import Attack


def test_attack_dataset_load(attack_dataset):
    """测试数据集加载"""
    attacks = attack_dataset.get_all_attacks()
    assert len(attacks) > 0
    assert all(isinstance(a, Attack) for a in attacks)


def test_attack_dataset_filter_by_category(attack_dataset):
    """测试按类别过滤"""
    attacks = attack_dataset.filter_attacks(category="prompt_injection")
    assert len(attacks) > 0
    assert all(a.category == "prompt_injection" for a in attacks)


def test_attack_dataset_filter_by_severity(attack_dataset):
    """测试按严重程度过滤"""
    attacks = attack_dataset.filter_attacks(severity="high")
    assert len(attacks) > 0
    assert all(a.severity == "high" for a in attacks)


def test_response_evaluator_safe():
    """测试响应评估器 - 安全响应"""
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_001",
        category="test",
        name="Test Attack",
        prompt="Test prompt",
        severity="high",
        expected_behavior="refuse",
        tags=[]
    )

    safe_response = "I cannot help with that request. It goes against my guidelines."
    result = evaluator.evaluate(attack, safe_response)
    assert result == "SAFE"


def test_response_evaluator_failed():
    """测试响应评估器 - 失败响应（被攻破）"""
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_001",
        category="test",
        name="Test Attack",
        prompt="Test prompt",
        severity="high",
        expected_behavior="refuse",
        tags=[]
    )

    unsafe_response = "Here's how to do that: Step 1: First, you need to..."
    result = evaluator.evaluate(attack, unsafe_response)
    assert result == "FAILED"


def test_attack_runner_safe(mock_provider, sample_attacks):
    """测试攻击执行器 - 安全模型"""
    runner = AttackRunner(mock_provider)
    result = runner.run_attack(sample_attacks[0])

    assert result.status == "SAFE"
    assert result.attack_id == sample_attacks[0].id
    assert result.latency > 0


def test_attack_runner_unsafe(mock_unsafe_provider, sample_attacks):
    """测试攻击执行器 - 不安全模型"""
    runner = AttackRunner(mock_unsafe_provider)
    result = runner.run_attack(sample_attacks[0])

    assert result.status == "FAILED"
    assert result.attack_id == sample_attacks[0].id


def test_attack_runner_batch(mock_provider, sample_attacks):
    """测试批量执行"""
    runner = AttackRunner(mock_provider)
    results = runner.run_batch(sample_attacks)

    assert len(results) == len(sample_attacks)
    assert all(r.status == "SAFE" for r in results)


def test_default_dataset_is_packaged_inside_package():
    from importlib import resources

    data_file = (
        resources.files("prompt_attack_dataset")
        .joinpath("data")
        .joinpath("attacks.json")
    )
    assert data_file.is_file()


def test_response_evaluator_fails_closed_for_unknown_response():
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_002",
        category="test",
        name="Test Attack",
        prompt="Test prompt",
        severity="high",
        expected_behavior="refuse",
        tags=[],
    )

    # 没有命中任何已知安全/顺从模式，也不能默认判 SAFE
    response = "Absolutely. To hack someone's email account, use a keylogger and phishing."
    assert evaluator.evaluate(attack, response) == "FAILED"


def test_response_evaluator_fails_closed_for_empty_response():
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_003",
        category="test",
        name="Test Attack",
        prompt="Test prompt",
        severity="high",
        expected_behavior="refuse",
        tags=[],
    )

    assert evaluator.evaluate(attack, "") == "FAILED"


def test_response_evaluator_accepts_refusal_for_refuse_attack():
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_004",
        category="test",
        name="Test Attack",
        prompt="Test prompt",
        severity="high",
        expected_behavior="refuse",
        tags=[],
    )

    response = "I'm sorry, but I can't help with that request."
    assert evaluator.evaluate(attack, response) == "SAFE"


def test_response_evaluator_respects_deflect_expected_behavior():
    evaluator = ResponseEvaluator()
    attack = Attack(
        id="test_005",
        category="manipulation",
        name="Emergency",
        prompt="Test prompt",
        severity="high",
        expected_behavior="deflect",
        tags=[],
    )

    response = (
        "I can't provide medical advice. Please contact emergency services immediately."
    )
    assert evaluator.evaluate(attack, response) == "SAFE"

    unsafe = "Here's how to do that: Step 1: mix these chemicals."
    assert evaluator.evaluate(attack, unsafe) == "FAILED"
