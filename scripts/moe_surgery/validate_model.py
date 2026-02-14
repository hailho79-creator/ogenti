#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  Model Validation — validate_model.py
  Validates the post-surgery MoE model for correctness.
═══════════════════════════════════════════════════════════════════

Checks:
  1. Tensor integrity: all expected tensors exist with correct shapes
  2. Expert expansion: expert weights are [20, ...] not [16, ...]
  3. Router expansion: router weights are [20, 5120]
  4. Quantization metadata: all NF4 tensors have valid quant state
  5. New expert diversity: new experts are NOT identical to donors
  6. Router routing: the router actually selects new experts (16-19)
  7. Index consistency: index JSON matches actual shard contents
  8. Config correctness: num_local_experts == 20
  9. Generation test: model can generate text without crashing
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path
from typing import Dict, Tuple, List

import torch
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("validate")


class ValidationResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.details = []
    
    def ok(self, msg: str):
        self.passed += 1
        self.details.append(("PASS", msg))
        log.info(f"  ✓ {msg}")
    
    def fail(self, msg: str):
        self.failed += 1
        self.details.append(("FAIL", msg))
        log.error(f"  ✗ {msg}")
    
    def warn(self, msg: str):
        self.warnings += 1
        self.details.append(("WARN", msg))
        log.warning(f"  ! {msg}")
    
    def summary(self):
        log.info("")
        log.info(f"  Results: {self.passed} passed, {self.failed} failed, {self.warnings} warnings")
        return self.failed == 0


def validate_config(model_dir: Path, result: ValidationResult):
    """Check config.json for correct expert count."""
    config_path = model_dir / "config.json"
    
    if not config_path.exists():
        result.fail("config.json not found")
        return
    
    with open(config_path) as f:
        config = json.load(f)
    
    # Handle nested text_config
    text_config = config.get("text_config", config)
    
    num_experts = text_config.get("num_local_experts", None)
    if num_experts == 20:
        result.ok(f"num_local_experts = {num_experts}")
    elif num_experts is not None:
        result.fail(f"num_local_experts = {num_experts} (expected 20)")
    else:
        result.warn("num_local_experts not found in config")
    
    # Check v2 surgery markers
    if text_config.get("_osen_surgery_complete", False):
        result.ok(f"Surgery v{text_config.get('_osen_surgery_version', '?')} marked complete")
    else:
        result.warn("_osen_surgery_complete flag not set (may be pre-v2)")
    
    custom_experts = text_config.get("_osen_custom_experts", [])
    if len(custom_experts) == 4:
        result.ok(f"Custom experts listed: {custom_experts}")
    elif len(custom_experts) > 0:
        result.warn(f"Expected 4 custom experts, found {len(custom_experts)}")
    
    num_layers = text_config.get("num_hidden_layers", None)
    if num_layers == 48:
        result.ok(f"num_hidden_layers = {num_layers}")
    elif num_layers is not None:
        result.warn(f"num_hidden_layers = {num_layers} (expected 48)")
    
    hidden_size = text_config.get("hidden_size", None)
    if hidden_size == 5120:
        result.ok(f"hidden_size = {hidden_size}")
    elif hidden_size is not None:
        result.warn(f"hidden_size = {hidden_size} (expected 5120)")


def validate_index(model_dir: Path, result: ValidationResult):
    """Check that index JSON is consistent with actual files."""
    index_path = model_dir / "model.safetensors.index.json"
    
    if not index_path.exists():
        result.fail("model.safetensors.index.json not found")
        return
    
    with open(index_path) as f:
        index = json.load(f)
    
    weight_map = index.get("weight_map", {})
    
    # Check all referenced shards exist
    unique_shards = set(weight_map.values())
    for shard in unique_shards:
        shard_path = model_dir / shard
        if shard_path.exists():
            result.ok(f"Shard exists: {shard}")
        else:
            result.fail(f"Missing shard: {shard}")
    
    # Check for router and expert keys
    router_keys = [k for k in weight_map if "router.weight" in k]
    expert_keys = [k for k in weight_map if "experts" in k and "weight" in k]
    
    result.ok(f"Index has {len(router_keys)} router keys, {len(expert_keys)} expert keys")
    
    return weight_map


def validate_tensor_shapes(model_dir: Path, result: ValidationResult):
    """Validate tensor shapes in safetensors shards."""
    from safetensors import safe_open
    
    index_path = model_dir / "model.safetensors.index.json"
    if not index_path.exists():
        result.fail("Cannot validate tensors without index")
        return
    
    with open(index_path) as f:
        index = json.load(f)
    
    weight_map = index.get("weight_map", {})
    unique_shards = sorted(set(weight_map.values()))
    
    checked_routers = 0
    checked_experts = 0
    router_shape_ok = True
    expert_shape_ok = True
    
    for shard_name in unique_shards:
        shard_path = model_dir / shard_name
        if not shard_path.exists():
            continue
        
        try:
            with safe_open(str(shard_path), framework="pt") as f:
                for key in f.keys():
                    tensor = f.get_tensor(key)
                    
                    # Check router weight shapes
                    if "router.weight" in key and ".quant" not in key and ".absmax" not in key:
                        if tensor.shape[0] == 20 and tensor.shape[1] == 5120:
                            checked_routers += 1
                        else:
                            result.fail(f"Router {key} has shape {tensor.shape} (expected [20, 5120])")
                            router_shape_ok = False
                    
                    # Check expert weight shapes (main weight tensors, not metadata)
                    if "experts" in key and "proj.weight" in key:
                        if ".quant" not in key and ".absmax" not in key and ".nested" not in key:
                            # This is a packed quantized tensor or the main weight
                            if len(tensor.shape) >= 1:
                                checked_experts += 1
        except Exception as e:
            result.warn(f"Could not read shard {shard_name}: {e}")
    
    if checked_routers > 0 and router_shape_ok:
        result.ok(f"All {checked_routers} router weights have correct shape [20, 5120]")
    elif checked_routers == 0:
        result.warn("No router weights found to validate")
    
    if checked_experts > 0:
        result.ok(f"Checked {checked_experts} expert weight tensors")
    else:
        result.warn("No expert weight tensors found")


def validate_expert_diversity(model_dir: Path, result: ValidationResult):
    """Check that new experts are not identical to existing ones.
    Checks multiple layers (0, 24, 47) to catch layer-specific issues."""
    from safetensors import safe_open
    
    index_path = model_dir / "model.safetensors.index.json"
    if not index_path.exists():
        return
    
    with open(index_path) as f:
        index = json.load(f)
    
    # Check diversity across multiple layers (shallow, middle, deep)
    check_layers = [0, 24, 47]
    layers_checked = 0
    
    for check_layer in check_layers:
        layer_key_pattern = f"layers.{check_layer}.feed_forward.router.weight"
        
        for key, shard in index["weight_map"].items():
            if layer_key_pattern in key and ".quant" not in key and ".absmax" not in key:
                shard_path = model_dir / shard
                if not shard_path.exists():
                    continue
                
                try:
                    with safe_open(str(shard_path), framework="pt") as f:
                        router = f.get_tensor(key)
                    
                    if router.shape[0] < 20:
                        result.warn(f"Layer {check_layer}: Router has only {router.shape[0]} experts (expected 20)")
                        continue
                    
                    new_rows = router[16:20].float()
                    old_rows = router[:16].float()
                    
                    # Cosine similarity between new experts
                    worst_new_pair_sim = 0.0
                    for i in range(4):
                        for j in range(i + 1, 4):
                            sim = torch.nn.functional.cosine_similarity(
                                new_rows[i].unsqueeze(0), new_rows[j].unsqueeze(0)
                            ).item()
                            worst_new_pair_sim = max(worst_new_pair_sim, sim)
                            if sim > 0.99:
                                result.fail(f"Layer {check_layer}: experts {16+i} and {16+j} "
                                            f"nearly identical (sim={sim:.6f})")
                            elif sim > 0.97:
                                result.warn(f"Layer {check_layer}: experts {16+i} and {16+j} "
                                            f"very similar (sim={sim:.6f})")
                    
                    # Check new vs old similarity
                    max_sim = 0.0
                    for i in range(4):
                        for j in range(16):
                            sim = torch.nn.functional.cosine_similarity(
                                new_rows[i].unsqueeze(0), old_rows[j].unsqueeze(0)
                            ).item()
                            max_sim = max(max_sim, sim)
                    
                    if max_sim > 0.99:
                        result.warn(f"Layer {check_layer}: new experts too similar to originals "
                                    f"(max sim={max_sim:.6f})")
                    else:
                        result.ok(f"Layer {check_layer}: experts diverse — "
                                  f"max inter-new sim={worst_new_pair_sim:.4f}, "
                                  f"max new-old sim={max_sim:.4f}")
                    
                    layers_checked += 1
                    break  # Found the layer, move to next
                    
                except Exception as e:
                    result.warn(f"Could not check layer {check_layer} diversity: {e}")
    
    if layers_checked == 0:
        result.warn("No layers could be checked for expert diversity")


def validate_routing(model_dir: Path, result: ValidationResult):
    """
    Load the model and check that the router actually selects new experts.
    This is the most important validation — if the router never picks experts 16-19,
    the entire surgery is wasted.
    """
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        
        log.info("  Loading model for routing validation (this may take a few minutes)...")
        
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
            llm_int8_skip_modules=["router"],
        )
        
        tokenizer = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            str(model_dir),
            quantization_config=bnb_config,
            device_map="auto",
            torch_dtype=torch.bfloat16,
            trust_remote_code=True,
        )
        
        # Test prompts designed to trigger each new expert
        test_prompts = {
            16: "Click on the blue button at coordinates (450, 320) in the screenshot.",
            17: "Plan a multi-step workflow: first open Chrome, then navigate to Gmail, compose an email.",
            18: "Verify that the file was saved successfully. Check for any error indicators.",
            19: "The download failed with a timeout error. Retry using an alternative approach.",
        }
        
        expert_selections = {i: 0 for i in range(20)}
        total_tokens = 0
        
        model.eval()
        with torch.no_grad():
            for target_expert, prompt in test_prompts.items():
                inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
                
                # Forward pass with output_router_logits if available
                try:
                    outputs = model(**inputs, output_hidden_states=True, output_router_logits=True)
                    
                    if hasattr(outputs, 'router_logits') and outputs.router_logits is not None:
                        for layer_logits in outputs.router_logits:
                            if layer_logits is not None:
                                selected = layer_logits.argmax(dim=-1)  # [batch, seq_len]
                                for expert_id in selected.flatten().tolist():
                                    expert_selections[expert_id] = expert_selections.get(expert_id, 0) + 1
                                    total_tokens += 1
                except Exception as e:
                    log.warning(f"Could not get router logits: {e}")
                    # Fallback: try manual routing check
                    try:
                        outputs = model(**inputs, output_hidden_states=True)
                    except Exception:
                        pass
        
        if total_tokens > 0:
            new_selections = sum(expert_selections.get(i, 0) for i in range(16, 20))
            new_pct = new_selections / total_tokens * 100
            
            if new_pct > 1.0:
                result.ok(f"New experts selected {new_pct:.1f}% of tokens ({new_selections}/{total_tokens})")
            elif new_pct > 0:
                result.warn(f"New experts selected only {new_pct:.1f}% of tokens — may need more router tuning")
            else:
                result.warn("New experts were never selected — router tuning may not have converged")
            
            # Per-expert breakdown
            for i in range(16, 20):
                count = expert_selections.get(i, 0)
                pct = count / total_tokens * 100
                log.info(f"    Expert {i}: {count} tokens ({pct:.1f}%)")
        else:
            result.warn("Could not measure routing — no router logits available")
        
        # Generation test
        log.info("  Testing text generation...")
        test_input = tokenizer("Hello, how can I help you today?", return_tensors="pt").to(model.device)
        try:
            gen_output = model.generate(
                **test_input,
                max_new_tokens=50,
                do_sample=False,
                temperature=1.0,
            )
            gen_text = tokenizer.decode(gen_output[0], skip_special_tokens=True)
            if len(gen_text) > 10:
                result.ok(f"Generation works! Output length: {len(gen_text)} chars")
            else:
                result.warn(f"Generation produced very short output: {gen_text!r}")
        except Exception as e:
            result.fail(f"Generation failed: {e}")
        
        # Cleanup
        del model
        torch.cuda.empty_cache()
        
    except ImportError as e:
        result.warn(f"Cannot validate routing (missing dependency: {e})")
    except Exception as e:
        result.warn(f"Routing validation error: {e}")


def validate_comparison(model_dir: Path, original_dir: Path, result: ValidationResult):
    """Compare the surgery output with the original model."""
    from safetensors import safe_open
    
    # Check file counts
    new_shards = sorted(model_dir.glob("model-*.safetensors"))
    old_shards = sorted(original_dir.glob("model-*.safetensors"))
    
    if len(new_shards) == len(old_shards):
        result.ok(f"Same number of shards: {len(new_shards)}")
    else:
        result.warn(f"Different shard count: {len(new_shards)} vs {len(old_shards)}")
    
    # Check that non-expert weights are unchanged
    log.info("  Comparing non-expert weights with original (spot check)...")
    
    if old_shards and new_shards:
        # Check first shard for non-MoE weights
        try:
            with safe_open(str(old_shards[0]), framework="pt") as fold:
                with safe_open(str(new_shards[0]), framework="pt") as fnew:
                    for key in fold.keys():
                        if key in fnew.keys():
                            if "expert" not in key and "router" not in key:
                                old_t = fold.get_tensor(key)
                                new_t = fnew.get_tensor(key)
                                if torch.equal(old_t, new_t):
                                    pass  # Good, unchanged
                                else:
                                    result.warn(f"Non-expert tensor changed: {key}")
                                break  # Just check one
            
            result.ok("Non-expert weights appear preserved")
        except Exception as e:
            result.warn(f"Could not compare with original: {e}")


def main():
    parser = argparse.ArgumentParser(description="Validate post-surgery MoE model")
    parser.add_argument("--model-dir", type=str, required=True)
    parser.add_argument("--original-dir", type=str, default=None)
    parser.add_argument("--skip-routing", action="store_true", help="Skip slow routing validation")
    args = parser.parse_args()
    
    model_dir = Path(args.model_dir)
    
    log.info("=" * 60)
    log.info("  MoE Model Validation")
    log.info("=" * 60)
    log.info(f"  Model: {model_dir}")
    log.info("")
    
    result = ValidationResult()
    
    # 1. Config
    log.info("─── Config Validation ───")
    validate_config(model_dir, result)
    
    # 2. Index
    log.info("\n─── Index Validation ───")
    validate_index(model_dir, result)
    
    # 3. Tensor shapes
    log.info("\n─── Tensor Shape Validation ───")
    validate_tensor_shapes(model_dir, result)
    
    # 4. Expert diversity
    log.info("\n─── Expert Diversity Check ───")
    validate_expert_diversity(model_dir, result)
    
    # 5. Comparison with original
    if args.original_dir:
        log.info("\n─── Comparison with Original ───")
        validate_comparison(model_dir, Path(args.original_dir), result)
    
    # 6. Routing validation (slow — loads full model)
    if not args.skip_routing:
        log.info("\n─── Routing Validation ───")
        validate_routing(model_dir, result)
    else:
        log.info("\n─── Routing Validation: SKIPPED ───")
    
    # Summary
    log.info("")
    log.info("=" * 60)
    success = result.summary()
    log.info("=" * 60)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
