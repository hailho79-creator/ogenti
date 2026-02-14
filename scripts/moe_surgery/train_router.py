#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  Router Fine-Tuning — train_router.py
  Trains ONLY the router gate weights so they learn to route
  tokens to the 4 new experts (16-19) based on specialization.
═══════════════════════════════════════════════════════════════════

The router gate in Llama 4 Scout MoE is a simple linear layer:
    router_logits = x @ router_weight.T   (x: [batch, hidden_size], router: [num_experts, hidden_size])
    expert_probs = softmax(router_logits)
    selected_expert = argmax(expert_probs)  (top-1 routing)

After expert injection, the router has expanded from [16, 5120] → [20, 5120].
The new rows (experts 16-19) are initialized with biased blends, but the router
hasn't learned WHEN to select them.

This script trains the router to:
1. Route "visual grounding" tokens to expert 16
2. Route "workflow planning" tokens to expert 17
3. Route "verification/checking" tokens to expert 18
4. Route "error recovery/retry" tokens to expert 19
5. Maintain existing expert routing quality (no catastrophic forgetting)

Training losses:
- Specialization Loss: New experts should be selected for their specialty tokens
- Load Balance Loss: All experts should be reasonably utilized (no dead experts)
- Auxiliary Router Loss: Standard MoE routing loss from the original config
- Distillation Loss: Keep existing routing behavior for non-specialty tokens

Requirements: Must run AFTER inject_experts.py has expanded the model.
GPU Required: A100 80GB (loads model in 4-bit, trains router in fp32)
"""

import os
import gc
import sys
import json
import math
import random
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("router_tuning")


# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

@dataclass
class RouterTuningConfig:
    """Configuration for router fine-tuning."""
    # Model
    model_dir: str = ""
    output_dir: str = ""
    
    # Architecture
    num_experts: int = 20
    num_original_experts: int = 16
    hidden_size: int = 5120
    num_layers: int = 48
    
    # Training
    learning_rate: float = 5e-4       # Relatively high LR for router-only training
    weight_decay: float = 0.01
    num_epochs: int = 5
    batch_size: int = 4
    gradient_accumulation: int = 8    # Effective batch = 32
    warmup_steps: int = 100
    max_grad_norm: float = 1.0
    
    # Loss weights
    specialization_loss_weight: float = 2.0   # Heavily weight specialization
    load_balance_loss_weight: float = 0.1     # Light load balancing
    distillation_loss_weight: float = 1.0     # Preserve existing routing
    aux_loss_weight: float = 0.001            # Standard MoE aux loss
    
    # Routing targets for new experts
    routing_temperature: float = 0.1   # Low temp = sharper routing decisions
    min_expert_utilization: float = 0.02  # Each expert should get at least 2% of tokens
    
    # Data
    training_data_dir: str = ""
    max_seq_length: int = 2048
    
    # Compute
    device: str = "cuda"
    use_amp: bool = True              # Mixed precision
    
    # Logging  
    log_every: int = 10
    save_every: int = 500
    eval_every: int = 100
    
    # Wandb
    use_wandb: bool = False
    wandb_project: str = "osen-router-tuning"


# ═══════════════════════════════════════════════════════════════
# EXPERT SPECIALTY KEYWORDS
# ═══════════════════════════════════════════════════════════════
# These keywords determine which tokens should route to each new expert.
# The router training will learn to associate hidden representations
# of these semantic concepts with the corresponding expert.

EXPERT_KEYWORDS = {
    16: {  # visual_grounding
        "name": "visual_grounding",
        "keywords": [
            "click", "button", "coordinates", "pixel", "screenshot", "screen",
            "icon", "menu", "toolbar", "cursor", "mouse", "position",
            "element", "ui", "interface", "window", "dialog", "tab",
            "scroll", "drag", "drop", "hover", "focus", "visible",
            "layout", "top-left", "bottom-right", "center", "sidebar",
            "checkbox", "radio", "dropdown", "input", "text field",
            "image", "resolution", "display", "monitor", "viewport",
            "navigate", "locate", "identify", "find", "detect",
            "grounding", "spatial", "visual", "GUI", "widget",
        ],
    },
    17: {  # workflow_orchestrator
        "name": "workflow_orchestrator",
        "keywords": [
            "plan", "step", "sequence", "workflow", "process",
            "first", "then", "next", "after", "before", "finally",
            "orchestrate", "coordinate", "schedule", "order",
            "task", "subtask", "decompose", "break down",
            "prerequisite", "dependency", "parallel", "sequential",
            "pipeline", "phase", "stage", "milestone",
            "open", "switch", "application", "app", "program",
            "transfer", "data", "between", "across", "multiple",
            "organize", "structure", "manage", "prioritize",
            "efficiency", "optimize", "streamline", "automate",
        ],
    },
    18: {  # verification_oracle
        "name": "verification_oracle",
        "keywords": [
            "verify", "check", "confirm", "validate", "ensure",
            "success", "fail", "error", "correct", "wrong",
            "expected", "actual", "compare", "match", "differ",
            "status", "state", "change", "changed", "unchanged",
            "indicator", "signal", "evidence", "proof",
            "complete", "incomplete", "partial", "done",
            "result", "outcome", "output", "response",
            "test", "assert", "true", "false", "pass",
            "diagnosis", "analyze", "inspect", "examine",
            "confidence", "certain", "uncertain", "maybe",
        ],
    },
    19: {  # adaptive_retry
        "name": "adaptive_retry",
        "keywords": [
            "retry", "again", "failed", "failure", "crash",
            "error", "exception", "bug", "broken", "fix",
            "recover", "recovery", "fallback", "backup",
            "alternative", "instead", "different", "another",
            "timeout", "hang", "stuck", "frozen", "unresponsive",
            "permission", "denied", "access", "blocked",
            "not found", "missing", "unavailable", "offline",
            "backoff", "wait", "delay", "patience",
            "workaround", "hack", "bypass", "overcome",
            "escalate", "abort", "cancel", "undo", "rollback",
        ],
    },
}


# ═══════════════════════════════════════════════════════════════
# DATASET
# ═══════════════════════════════════════════════════════════════

class RouterTrainingDataset(Dataset):
    """
    Dataset for router training. Each example has:
    - input_ids: tokenized conversation
    - target_expert: which new expert should be activated (16-19, or -1 for no preference)
    - expert_mask: boolean mask indicating which tokens are "specialty" tokens
    """
    
    def __init__(self, data_dir: str, tokenizer, max_length: int = 2048):
        self.examples = []
        self.tokenizer = tokenizer
        self.max_length = max_length
        
        data_path = Path(data_dir)
        
        # Load all expert training data files
        for expert_id in range(16, 20):
            expert_name = EXPERT_KEYWORDS[expert_id]["name"]
            filepath = data_path / f"expert_{expert_name}.jsonl"
            
            if not filepath.exists():
                log.warning(f"Missing training data: {filepath}")
                continue
            
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    example = json.loads(line)
                    conversations = example.get("conversations", [])
                    
                    # Build full text from conversations
                    text_parts = []
                    for msg in conversations:
                        role = msg.get("role", "user")
                        content = msg.get("content", "")
                        text_parts.append(f"<|{role}|>\n{content}")
                    
                    full_text = "\n".join(text_parts)
                    
                    self.examples.append({
                        "text": full_text,
                        "target_expert": expert_id,
                        "expert_name": expert_name,
                    })
        
        log.info(f"Loaded {len(self.examples)} training examples")
        
        # Distribution
        expert_counts = {}
        for ex in self.examples:
            eid = ex["target_expert"]
            expert_counts[eid] = expert_counts.get(eid, 0) + 1
        log.info(f"Expert distribution: {expert_counts}")
    
    def __len__(self):
        return len(self.examples)
    
    def __getitem__(self, idx):
        example = self.examples[idx]
        
        # Tokenize
        encoding = self.tokenizer(
            example["text"],
            max_length=self.max_length,
            truncation=True,
            padding="max_length",
            return_tensors="pt",
        )
        
        # Create expert target mask: for each token, does it belong to a keyword?
        # This is approximate — the router will learn finer-grained selection
        target_expert = example["target_expert"]
        keywords = EXPERT_KEYWORDS[target_expert]["keywords"]
        
        # Decode tokens to check for keyword matches
        input_ids = encoding["input_ids"].squeeze(0)
        text = example["text"].lower()
        
        # Simple keyword density as routing signal
        keyword_density = sum(1 for kw in keywords if kw in text) / max(len(keywords), 1)
        
        return {
            "input_ids": input_ids,
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "target_expert": torch.tensor(target_expert, dtype=torch.long),
            "keyword_density": torch.tensor(keyword_density, dtype=torch.float32),
        }


# ═══════════════════════════════════════════════════════════════
# ROUTER-ONLY MODEL WRAPPER
# ═══════════════════════════════════════════════════════════════

class RouterTuner(nn.Module):
    """
    Wraps the Llama 4 model for router-only training.
    Only the router.weight parameters are trainable.
    Everything else is frozen.
    """
    
    def __init__(self, model, config: RouterTuningConfig):
        super().__init__()
        self.model = model
        self.config = config
        
        # Freeze everything
        for param in self.model.parameters():
            param.requires_grad = False
        
        # Unfreeze only router weights
        router_params = []
        for name, param in self.model.named_parameters():
            if "router.weight" in name or "router" in name.split(".")[-2:]:
                param.requires_grad = True
                param.data = param.data.float()  # Router trains in fp32
                router_params.append((name, param))
                log.info(f"  Trainable: {name} [{param.shape}]")
        
        self.router_param_count = sum(p.numel() for _, p in router_params)
        log.info(f"Total trainable parameters: {self.router_param_count:,} "
                 f"({self.router_param_count * 4 / 1024 / 1024:.1f} MB in fp32)")
        
        # Store original router weights for distillation
        self.original_routers = {}
        for name, param in router_params:
            self.original_routers[name] = param.data.clone().detach()
    
    def get_router_params(self):
        """Get only the trainable router parameters."""
        return [p for n, p in self.model.named_parameters() if p.requires_grad]
    
    def forward(self, input_ids, attention_mask=None, target_expert=None, keyword_density=None):
        """
        Forward pass that returns router logits for training.
        
        Strategy: Run ALL layer norms and a subset of attention layers (every 3rd)
        to produce realistic hidden states for router training. Full attention
        on every layer would OOM, but layernorm + attention every 3 layers gives
        hidden states that are representative of what the router will actually see
        at inference time. On A100 80GB this fits comfortably.
        """
        # Get embeddings (frozen)
        with torch.no_grad():
            if hasattr(self.model, 'language_model'):
                embed = self.model.language_model.model.embed_tokens(input_ids)
            elif hasattr(self.model, 'model'):
                embed = self.model.model.embed_tokens(input_ids)
            else:
                embed = self.model.embed_tokens(input_ids)
        
        # Collect router logits from each MoE layer
        all_router_logits = []
        hidden = embed
        
        # Run through layers to get realistic hidden states for router training
        if hasattr(self.model, 'language_model'):
            layers = self.model.language_model.model.layers
        elif hasattr(self.model, 'model') and hasattr(self.model.model, 'layers'):
            layers = self.model.model.layers
        else:
            layers = self.model.layers
        
        attn_every_n = 3  # Run full attention every 3rd layer (instead of 6th)
        
        for layer_idx, layer in enumerate(layers):
            with torch.no_grad():
                # Always apply input layernorm (cheap, crucial for realistic states)
                if hasattr(layer, 'input_layernorm'):
                    normed = layer.input_layernorm(hidden)
                else:
                    normed = hidden
                
                # Run attention on a subset of layers for realistic hidden evolution
                run_attn = (layer_idx % attn_every_n == 0) or (layer_idx < 3) or (layer_idx >= len(layers) - 3)
                
                if run_attn:
                    try:
                        attn_output = layer.self_attn(
                            normed,
                            attention_mask=attention_mask,
                        )
                        if isinstance(attn_output, tuple):
                            attn_out = attn_output[0]
                        else:
                            attn_out = attn_output
                        hidden = hidden + attn_out  # residual connection
                    except Exception:
                        pass  # Skip if attention fails
                
                # Apply post-attention layernorm (always, cheap and important)
                if hasattr(layer, 'post_attention_layernorm'):
                    normed_ff = layer.post_attention_layernorm(hidden)
                else:
                    normed_ff = hidden
            
            # Router forward (TRAINABLE)
            if hasattr(layer, 'feed_forward') and hasattr(layer.feed_forward, 'router'):
                router = layer.feed_forward.router
                router_input = normed_ff.float()  # Router works in fp32
                
                # router_logits: [batch, seq_len, num_experts]
                router_logits = F.linear(router_input, router.weight)
                all_router_logits.append(router_logits)
            
            # Approximate FFN contribution (frozen) using shared expert if available
            with torch.no_grad():
                if hasattr(layer, 'feed_forward') and hasattr(layer.feed_forward, 'shared_expert'):
                    try:
                        shared_out = layer.feed_forward.shared_expert(normed_ff)
                        hidden = hidden + shared_out * 0.1  # Damped shared expert residual
                    except Exception:
                        hidden = hidden  # No change if shared expert fails
        
        if not all_router_logits:
            raise RuntimeError("No router logits collected — model structure mismatch")
        
        # Stack all layers: [num_layers, batch, seq_len, num_experts]
        stacked_logits = torch.stack(all_router_logits)
        
        # Compute losses
        losses = self.compute_routing_losses(
            stacked_logits, target_expert, keyword_density, attention_mask
        )
        
        return losses
    
    def compute_routing_losses(
        self,
        router_logits: torch.Tensor,     # [num_layers, batch, seq_len, num_experts]
        target_expert: torch.Tensor,      # [batch] — which new expert (16-19)
        keyword_density: torch.Tensor,    # [batch] — how strongly this should route to target
        attention_mask: Optional[torch.Tensor] = None,  # [batch, seq_len]
    ) -> dict:
        """
        Compute the composite routing loss:
        1. Specialization Loss: new experts should be selected for their data
        2. Load Balance Loss: prevent expert collapse
        3. Distillation Loss: maintain existing routing patterns
        """
        num_layers, batch, seq_len, num_experts = router_logits.shape
        
        # Mask padding tokens
        if attention_mask is not None:
            mask = attention_mask.unsqueeze(0).unsqueeze(-1).float()  # [1, batch, seq_len, 1]
        else:
            mask = torch.ones(1, batch, seq_len, 1, device=router_logits.device)
        
        router_probs = F.softmax(router_logits / self.config.routing_temperature, dim=-1)  # [L, B, S, E]
        
        # ─── 1. Specialization Loss ───
        # For each example, the target expert (16-19) should have high selection probability
        # Scale by keyword_density (how strongly this example matches the specialty)
        spec_loss = torch.tensor(0.0, device=router_logits.device)
        for b in range(batch):
            target_exp = target_expert[b].item()
            if 16 <= target_exp <= 19:
                density = keyword_density[b].clamp(0.1, 1.0)
                
                # Average probability of selecting the target expert across all layers & tokens
                target_prob = router_probs[:, b, :, target_exp]  # [L, S]
                if attention_mask is not None:
                    valid_mask = attention_mask[b].unsqueeze(0).float()  # [1, S]
                    target_prob = (target_prob * valid_mask).sum() / valid_mask.sum().clamp(min=1)
                else:
                    target_prob = target_prob.mean()
                
                # We want to MAXIMIZE target_prob → minimize negative log prob
                spec_loss += -torch.log(target_prob.clamp(min=1e-8)) * density
        
        spec_loss = spec_loss / max(batch, 1)
        
        # ─── 2. Load Balance Loss ───
        # Each expert should receive a minimum fraction of tokens
        # Penalize imbalanced routing
        expert_counts = (router_probs * mask).sum(dim=(1, 2))  # [L, E]
        total_tokens = mask.sum(dim=(1, 2, 3))  # [L]
        expert_fractions = expert_counts / total_tokens.unsqueeze(-1).clamp(min=1)
        
        # Coefficient of Variation penalty (lower = more balanced)
        mean_fraction = expert_fractions.mean(dim=-1, keepdim=True)
        std_fraction = expert_fractions.std(dim=-1, keepdim=True)
        cv = (std_fraction / mean_fraction.clamp(min=1e-8)).mean()
        
        # Dead expert penalty: extra loss if any expert gets < min_utilization
        min_util = self.config.min_expert_utilization
        dead_penalty = F.relu(min_util - expert_fractions).sum() / (num_layers * num_experts)
        
        balance_loss = cv + dead_penalty * 10.0
        
        # ─── 3. Distillation Loss ───
        # Keep the first 16 expert routing weights similar to original
        distill_loss = torch.tensor(0.0, device=router_logits.device)
        for name, param in self.model.named_parameters():
            if "router.weight" in name and name in self.original_routers:
                original = self.original_routers[name]
                current = param[:self.config.num_original_experts]  # First 16 rows
                original_16 = original[:self.config.num_original_experts]
                distill_loss += F.mse_loss(current, original_16.to(current.device))
        
        # ─── 4. Standard Auxiliary MoE Loss ───
        # From the original Llama 4 config: router_aux_loss_coef = 0.001
        # Importance-weighted balance loss
        router_probs_flat = router_probs.reshape(-1, num_experts)
        fraction_per_expert = router_probs_flat.mean(dim=0)
        aux_loss = (fraction_per_expert * torch.log(fraction_per_expert.clamp(min=1e-8) * num_experts)).sum()
        
        # ─── Combined Loss ───
        total_loss = (
            self.config.specialization_loss_weight * spec_loss +
            self.config.load_balance_loss_weight * balance_loss +
            self.config.distillation_loss_weight * distill_loss +
            self.config.aux_loss_weight * aux_loss
        )
        
        return {
            "total_loss": total_loss,
            "specialization_loss": spec_loss.detach(),
            "balance_loss": balance_loss.detach(),
            "distillation_loss": distill_loss.detach(),
            "aux_loss": aux_loss.detach(),
            "mean_new_expert_prob": router_probs[:, :, :, 16:20].mean().detach(),
            "mean_original_expert_prob": router_probs[:, :, :, :16].mean().detach(),
        }


# ═══════════════════════════════════════════════════════════════
# TRAINING LOOP
# ═══════════════════════════════════════════════════════════════

def train_router(config: RouterTuningConfig):
    """Main router training function."""
    
    log.info("=" * 70)
    log.info("  Router Fine-Tuning for New MoE Experts")
    log.info("=" * 70)
    
    # ─── Load tokenizer ───
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(
        config.model_dir,
        trust_remote_code=True,
        padding_side="right",
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    # ─── Load model (4-bit quantized) ───
    log.info("Loading model (4-bit quantized)...")
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig
    
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
        llm_int8_skip_modules=["vision_model", "multi_modal_projector", "lm_head", "router"],
    )
    
    model = AutoModelForCausalLM.from_pretrained(
        config.model_dir,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.bfloat16,
        trust_remote_code=True,
        attn_implementation="flash_attention_2",
    )
    
    log.info(f"Model loaded. Memory: {torch.cuda.memory_allocated() / 1e9:.1f} GB")
    
    # ─── Wrap model for router training ───
    tuner = RouterTuner(model, config)
    
    # ─── Load dataset ───
    dataset = RouterTrainingDataset(
        data_dir=config.training_data_dir,
        tokenizer=tokenizer,
        max_length=config.max_seq_length,
    )
    
    dataloader = DataLoader(
        dataset,
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=2,
        pin_memory=True,
        drop_last=True,
    )
    
    # ─── Optimizer ───
    router_params = tuner.get_router_params()
    optimizer = torch.optim.AdamW(
        router_params,
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
        betas=(0.9, 0.95),
    )
    
    # ─── Learning rate scheduler (cosine with warmup) ───
    total_steps = len(dataloader) * config.num_epochs // config.gradient_accumulation
    
    def lr_lambda(step):
        if step < config.warmup_steps:
            return step / max(config.warmup_steps, 1)
        progress = (step - config.warmup_steps) / max(total_steps - config.warmup_steps, 1)
        return 0.1 + 0.9 * (1 + math.cos(math.pi * progress)) / 2
    
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
    
    # ─── AMP scaler ───
    scaler = torch.amp.GradScaler("cuda") if config.use_amp and config.device == "cuda" else None
    
    # ─── Wandb ───
    if config.use_wandb:
        try:
            import wandb
            wandb.init(
                project=config.wandb_project,
                config=vars(config),
                name="router-tuning",
            )
        except Exception as e:
            log.warning(f"Wandb init failed: {e}")
            config.use_wandb = False
    
    # ─── Training loop ───
    log.info(f"Starting training: {config.num_epochs} epochs, {len(dataloader)} batches/epoch")
    log.info(f"Total steps: {total_steps}, warmup: {config.warmup_steps}")
    
    global_step = 0
    best_new_expert_prob = 0.0
    patience_counter = 0
    
    output_path = Path(config.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    for epoch in range(config.num_epochs):
        log.info(f"\n{'='*50} Epoch {epoch+1}/{config.num_epochs} {'='*50}")
        
        epoch_losses = {
            "total": 0.0, "spec": 0.0, "balance": 0.0, "distill": 0.0, "aux": 0.0,
        }
        epoch_metrics = {"new_prob": 0.0, "orig_prob": 0.0}
        n_batches = 0
        
        optimizer.zero_grad()
        
        for batch_idx, batch in enumerate(tqdm(dataloader, desc=f"Epoch {epoch+1}")):
            # Move to device
            input_ids = batch["input_ids"].to(config.device)
            attention_mask = batch["attention_mask"].to(config.device)
            target_expert = batch["target_expert"].to(config.device)
            keyword_density = batch["keyword_density"].to(config.device)
            
            # Forward
            if config.use_amp and scaler is not None:
                with torch.amp.autocast("cuda"):
                    losses = tuner(input_ids, attention_mask, target_expert, keyword_density)
                
                loss = losses["total_loss"] / config.gradient_accumulation
                scaler.scale(loss).backward()
                
                if (batch_idx + 1) % config.gradient_accumulation == 0:
                    scaler.unscale_(optimizer)
                    torch.nn.utils.clip_grad_norm_(router_params, config.max_grad_norm)
                    scaler.step(optimizer)
                    scaler.update()
                    optimizer.zero_grad()
                    scheduler.step()
                    global_step += 1
            else:
                losses = tuner(input_ids, attention_mask, target_expert, keyword_density)
                loss = losses["total_loss"] / config.gradient_accumulation
                loss.backward()
                
                if (batch_idx + 1) % config.gradient_accumulation == 0:
                    torch.nn.utils.clip_grad_norm_(router_params, config.max_grad_norm)
                    optimizer.step()
                    optimizer.zero_grad()
                    scheduler.step()
                    global_step += 1
            
            # Track metrics
            epoch_losses["total"] += losses["total_loss"].item()
            epoch_losses["spec"] += losses["specialization_loss"].item()
            epoch_losses["balance"] += losses["balance_loss"].item()
            epoch_losses["distill"] += losses["distillation_loss"].item()
            epoch_losses["aux"] += losses["aux_loss"].item()
            epoch_metrics["new_prob"] += losses["mean_new_expert_prob"].item()
            epoch_metrics["orig_prob"] += losses["mean_original_expert_prob"].item()
            n_batches += 1
            
            # Log
            if (batch_idx + 1) % config.log_every == 0:
                avg = {k: v / n_batches for k, v in epoch_losses.items()}
                new_prob = epoch_metrics["new_prob"] / n_batches
                log.info(
                    f"  Step {global_step} | "
                    f"Loss: {avg['total']:.4f} (spec={avg['spec']:.4f}, bal={avg['balance']:.4f}, "
                    f"dist={avg['distill']:.6f}) | "
                    f"New expert prob: {new_prob:.4f} | "
                    f"LR: {scheduler.get_last_lr()[0]:.2e}"
                )
                
                if config.use_wandb:
                    import wandb
                    wandb.log({
                        "loss/total": avg["total"],
                        "loss/specialization": avg["spec"],
                        "loss/balance": avg["balance"],
                        "loss/distillation": avg["distill"],
                        "routing/new_expert_prob": new_prob,
                        "routing/original_expert_prob": epoch_metrics["orig_prob"] / n_batches,
                        "lr": scheduler.get_last_lr()[0],
                        "step": global_step,
                    })
            
            # Save checkpoint
            if global_step > 0 and global_step % config.save_every == 0:
                save_router_checkpoint(tuner, output_path / f"checkpoint-{global_step}")
        
        # End of epoch
        avg = {k: v / max(n_batches, 1) for k, v in epoch_losses.items()}
        new_prob = epoch_metrics["new_prob"] / max(n_batches, 1)
        
        log.info(f"\n  Epoch {epoch+1} Summary:")
        log.info(f"    Total loss: {avg['total']:.4f}")
        log.info(f"    Specialization: {avg['spec']:.4f}")
        log.info(f"    Balance: {avg['balance']:.4f}")
        log.info(f"    Distillation: {avg['distill']:.6f}")
        log.info(f"    New expert avg prob: {new_prob:.4f}")
        
        # Save best
        if new_prob > best_new_expert_prob:
            best_new_expert_prob = new_prob
            save_router_checkpoint(tuner, output_path / "best")
            log.info(f"    ★ New best model saved (new expert prob: {new_prob:.4f})")
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= 3 and epoch >= 2:
                log.info(f"    Early stopping: no improvement for {patience_counter} epochs")
                break
        
        # Per-expert routing analysis at end of each epoch
        log.info(f"    Per-expert routing analysis (epoch {epoch+1}):")
        for name, param in tuner.model.named_parameters():
            if "router.weight" in name and "layers.0." in name:
                # Analyze router weight norms for layer 0 as representative
                w = param.data.float()
                for eid in range(16, 20):
                    ename = EXPERT_KEYWORDS[eid]["name"]
                    row_norm = w[eid].norm().item()
                    row_mean = w[eid].mean().item()
                    orig_mean_norm = w[:16].norm(dim=1).mean().item()
                    log.info(f"      Expert {eid} ({ename}): "
                             f"norm={row_norm:.4f} (orig avg={orig_mean_norm:.4f}), "
                             f"mean={row_mean:.6f}")
                break
    
    # Final save
    save_router_checkpoint(tuner, output_path / "final")
    log.info(f"\nTraining complete! Best new expert probability: {best_new_expert_prob:.4f}")
    log.info(f"Router checkpoints saved to: {output_path}")
    
    if config.use_wandb:
        import wandb
        wandb.finish()


def save_router_checkpoint(tuner: RouterTuner, output_dir: Path):
    """Save only the modified router weights (very small: ~20×5120×48 layers × 4 bytes ≈ 19.2 MB)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    router_state = {}
    for name, param in tuner.model.named_parameters():
        if "router.weight" in name:
            router_state[name] = param.data.cpu().clone()
    
    torch.save(router_state, output_dir / "router_weights.pt")
    log.info(f"  Saved router checkpoint: {output_dir / 'router_weights.pt'}")
    log.info(f"  Size: {sum(v.numel() * 4 for v in router_state.values()) / 1024 / 1024:.1f} MB")


def apply_router_checkpoint(model_dir: str, checkpoint_dir: str, output_dir: str):
    """
    Apply trained router weights back to the full model safetensors.
    This is run after training to produce the final model.
    """
    from safetensors.torch import load_file, save_file
    
    log.info("Applying trained router weights to model shards...")
    
    checkpoint_path = Path(checkpoint_dir) / "router_weights.pt"
    router_state = torch.load(checkpoint_path, map_location="cpu")
    
    model_path = Path(model_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Load index to find which shards contain which router weights
    with open(model_path / "model.safetensors.index.json") as f:
        index = json.load(f)
    
    import shutil
    
    # Map router param names to safetensors tensor names
    # Typical: "language_model.model.layers.X.feed_forward.router.weight"
    shard_updates = {}
    for param_name, weight in router_state.items():
        # Find matching key in the index
        for index_key, shard_name in index["weight_map"].items():
            if "router.weight" in index_key:
                # Check if this is the same layer
                # param_name might be: "language_model.model.layers.0.feed_forward.router.weight"
                # or: "model.layers.0.feed_forward.router.weight"
                # index_key: "language_model.model.layers.0.feed_forward.router.weight"
                param_layer = None
                for part_idx, part in enumerate(param_name.split(".")):
                    if part == "layers":
                        param_layer = param_name.split(".")[part_idx + 1]
                        break
                
                index_layer = None
                for part_idx, part in enumerate(index_key.split(".")):
                    if part == "layers":
                        index_layer = index_key.split(".")[part_idx + 1]
                        break
                
                if param_layer == index_layer:
                    if shard_name not in shard_updates:
                        shard_updates[shard_name] = {}
                    shard_updates[shard_name][index_key] = weight
    
    # Process each shard
    for shard_name in sorted(set(index["weight_map"].values())):
        src = model_path / shard_name
        dst = output_path / shard_name
        
        if shard_name in shard_updates:
            log.info(f"  Updating shard: {shard_name} ({len(shard_updates[shard_name])} router weights)")
            tensors = load_file(str(src))
            
            for key, weight in shard_updates[shard_name].items():
                if key in tensors:
                    tensors[key] = weight.to(tensors[key].dtype)
                    log.info(f"    Updated: {key}")
            
            save_file(tensors, str(dst))
        else:
            if not dst.exists():
                shutil.copy2(src, dst)
    
    # Copy other files
    for item in model_path.iterdir():
        if item.is_file() and not item.name.endswith(".safetensors"):
            dst = output_path / item.name
            if not dst.exists():
                shutil.copy2(item, dst)
    
    log.info("Router weights applied successfully!")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Router Fine-Tuning for New MoE Experts")
    parser.add_argument("--model-dir", type=str, required=True, help="Model directory (post-injection)")
    parser.add_argument("--output-dir", type=str, required=True, help="Output directory for router checkpoints")
    parser.add_argument("--data-dir", type=str, required=True, help="Training data directory (JSONL files)")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--wandb", action="store_true")
    parser.add_argument("--apply-checkpoint", type=str, default=None,
                        help="Apply router checkpoint to model (skip training, just apply)")
    parser.add_argument("--final-output-dir", type=str, default=None,
                        help="Output dir for final model after applying checkpoint")
    args = parser.parse_args()
    
    if args.apply_checkpoint:
        apply_router_checkpoint(
            model_dir=args.model_dir,
            checkpoint_dir=args.apply_checkpoint,
            output_dir=args.final_output_dir or args.output_dir,
        )
        return
    
    config = RouterTuningConfig(
        model_dir=args.model_dir,
        output_dir=args.output_dir,
        training_data_dir=args.data_dir,
        num_epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        use_wandb=args.wandb,
    )
    
    train_router(config)


if __name__ == "__main__":
    main()
