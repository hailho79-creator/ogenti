'use client';

import { useState, useEffect, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Key, Cpu, Plus, Trash2, TestTube, CheckCircle2,
  AlertCircle, Loader2, Eye, EyeOff, Save, Settings,
  Globe, Server, Shield, Bell, User as UserIcon, CreditCard, Crown, Zap
} from 'lucide-react';
import { useSettingsStore } from '@/store/settingsStore';
import { useAuthStore } from '@/store/authStore';
import { Button } from '@/components/common/Button';
import { Modal } from '@/components/common/Modal';
import { EmptyState } from '@/components/common/Loading';
import { PricingSection } from '@/components/subscription/PricingSection';
import { api } from '@/lib/api';
import toast from 'react-hot-toast';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';

const LLM_PROVIDERS = [
  { value: 'OPENAI', label: 'OpenAI', description: 'GPT-4o, o1, o3, etc.', color: '#10a37f' },
  { value: 'ANTHROPIC', label: 'Anthropic', description: 'Claude Sonnet, Opus, Haiku', color: '#d4a574' },
  { value: 'GOOGLE', label: 'Google AI', description: 'Gemini 2.0, 1.5 Pro/Flash', color: '#4285f4' },
  { value: 'MISTRAL', label: 'Mistral', description: 'Mistral Large, Codestral', color: '#ff7000' },
  { value: 'LOCAL', label: 'Local / Ollama', description: 'Self-hosted models via Ollama', color: '#888' },
  { value: 'CUSTOM', label: 'Custom Endpoint', description: 'Any OpenAI-compatible API', color: '#666' },
];

export default function SettingsPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center py-20"><Loader2 className="animate-spin text-text-tertiary" size={32} /></div>}>
      <SettingsPageInner />
    </Suspense>
  );
}

function SettingsPageInner() {
  const { user, isAuthenticated } = useAuthStore();
  const {
    llmConfigs, fetchLLMConfigs, saveLLMConfig,
    deleteLLMConfig, testLLMConfig, settings, fetchSettings,
  } = useSettingsStore();

  const searchParams = useSearchParams();
  const initialTab = searchParams.get('tab') === 'subscription' ? 'subscription' : 'llm';
  const [activeTab, setActiveTab] = useState<'llm' | 'subscription' | 'profile' | 'notifications'>(initialTab);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingConfig, setEditingConfig] = useState<any>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { success: boolean; message: string }>>({});

  useEffect(() => {
    if (isAuthenticated) {
      fetchLLMConfigs();
      fetchSettings();
    }
  }, [isAuthenticated, fetchLLMConfigs, fetchSettings]);

  const handleTest = async (configId: string) => {
    setTestingId(configId);
    try {
      const result = await testLLMConfig(configId);
      setTestResults(prev => ({
        ...prev,
        [configId]: { success: true, message: result?.message || 'Connection successful' },
      }));
      toast.success('LLM connection successful');
    } catch (err: any) {
      setTestResults(prev => ({
        ...prev,
        [configId]: { success: false, message: err.message || 'Connection failed' },
      }));
      toast.error(err.message || 'Connection test failed');
    } finally {
      setTestingId(null);
    }
  };

  const handleDelete = async (configId: string) => {
    if (!confirm('Delete this LLM configuration?')) return;
    try {
      await deleteLLMConfig(configId);
      toast.success('Configuration deleted');
    } catch (err: any) {
      toast.error(err.message || 'Failed to delete');
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="flex items-center justify-center h-full">
        <EmptyState
          icon={<Settings size={48} />}
          title="Sign in to access settings"
          action={{ label: 'Sign In', onClick: () => window.location.href = '/auth/login' }}
        />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 px-6 py-12">
      <h1 className="text-3xl font-bold">Settings</h1>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-border-primary">
        {[
          { key: 'llm', label: 'LLM Configuration', icon: <Cpu size={14} /> },
          { key: 'subscription', label: 'Subscription', icon: <Crown size={14} /> },
          { key: 'profile', label: 'Profile', icon: <UserIcon size={14} /> },
          { key: 'notifications', label: 'Notifications', icon: <Bell size={14} /> },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key as any)}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium transition-all border-b-2 -mb-px ${
              activeTab === tab.key
                ? 'text-white border-white'
                : 'text-text-tertiary border-transparent hover:text-text-secondary'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* LLM Tab */}
      {activeTab === 'llm' && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="space-y-6"
        >
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">LLM Providers</h2>
              <p className="text-sm text-text-secondary mt-1">
                Configure the AI models that power your agents. Agents are plugins — you control which LLM they use.
              </p>
            </div>
            <Button
              size="sm"
              icon={<Plus size={14} />}
              onClick={() => { setEditingConfig(null); setShowAddModal(true); }}
            >
              Add Provider
            </Button>
          </div>

          {llmConfigs.length === 0 ? (
            <div className="card p-8">
              <EmptyState
                icon={<Key size={40} />}
                title="No LLM configured"
                description="Add your API key for OpenAI, Anthropic, or another provider to start running agents."
                action={{
                  label: 'Add Provider',
                  onClick: () => setShowAddModal(true),
                }}
              />
            </div>
          ) : (
            <div className="space-y-3">
              {llmConfigs.map((config) => {
                const provider = LLM_PROVIDERS.find(p => p.value === config.provider);
                const testResult = testResults[config.id];
                return (
                  <motion.div
                    key={config.id}
                    layout
                    className="card p-4"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div
                          className="w-10 h-10 rounded-xl flex items-center justify-center text-xs font-bold"
                          style={{ backgroundColor: `${provider?.color || '#666'}20`, color: provider?.color || '#666' }}
                        >
                          {provider?.label?.[0] || 'C'}
                        </div>
                        <div>
                          <div className="font-medium text-sm flex items-center gap-2">
                            {provider?.label || config.provider}
                            {config.isDefault && (
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-accent/20 text-accent">Default</span>
                            )}
                          </div>
                          <div className="text-xs text-text-tertiary flex items-center gap-2">
                            <span>Model: {config.model}</span>
                            {config.apiKey && (
                              <span>Key: ••••{config.apiKey.slice(-4)}</span>
                            )}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {/* Test result indicator */}
                        {testResult && (
                          <span className={`text-xs flex items-center gap-1 ${testResult.success ? 'text-success' : 'text-error'}`}>
                            {testResult.success ? <CheckCircle2 size={12} /> : <AlertCircle size={12} />}
                            {testResult.success ? 'Connected' : 'Failed'}
                          </span>
                        )}

                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleTest(config.id)}
                          loading={testingId === config.id}
                          icon={<TestTube size={12} />}
                        >
                          Test
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => { setEditingConfig(config); setShowAddModal(true); }}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(config.id)}
                          icon={<Trash2 size={12} />}
                          className="text-error hover:text-error"
                        />
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          )}

          {/* Provider quick-add grid */}
          <div>
            <h3 className="text-sm font-semibold text-text-tertiary uppercase tracking-wider mb-3">Available Providers</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {LLM_PROVIDERS.map((provider) => {
                const isConfigured = llmConfigs.some(c => c.provider === provider.value);
                return (
                  <button
                    key={provider.value}
                    onClick={() => {
                      setEditingConfig({ provider: provider.value });
                      setShowAddModal(true);
                    }}
                    className={`p-3 rounded-xl border text-left transition-all ${
                      isConfigured
                        ? 'border-border-active bg-bg-active'
                        : 'border-border-primary bg-bg-secondary hover:border-border-secondary hover:bg-bg-elevated'
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <div
                        className="w-6 h-6 rounded-md flex items-center justify-center text-[10px] font-bold"
                        style={{ backgroundColor: `${provider.color}20`, color: provider.color }}
                      >
                        {provider.label[0]}
                      </div>
                      <span className="text-sm font-medium">{provider.label}</span>
                      {isConfigured && <CheckCircle2 size={12} className="text-success ml-auto" />}
                    </div>
                    <p className="text-[11px] text-text-tertiary">{provider.description}</p>
                  </button>
                );
              })}
            </div>
          </div>
        </motion.div>
      )}

      {/* Profile Tab */}
      {activeTab === 'profile' && (
        <ProfileSettings />
      )}

      {/* Subscription Tab */}
      {activeTab === 'subscription' && (
        <SubscriptionSettings />
      )}

      {/* Notifications Tab */}
      {activeTab === 'notifications' && (
        <NotificationSettings />
      )}

      {/* Add/Edit LLM Modal */}
      <LLMConfigModal
        isOpen={showAddModal}
        onClose={() => { setShowAddModal(false); setEditingConfig(null); }}
        initialConfig={editingConfig}
        onSave={async (data) => {
          await saveLLMConfig(data);
          setShowAddModal(false);
          setEditingConfig(null);
        }}
      />
    </div>
  );
}

/* ========== LLM Config Modal ========== */

interface LLMConfigModalProps {
  isOpen: boolean;
  onClose: () => void;
  initialConfig?: any;
  onSave: (data: any) => Promise<void>;
}

function LLMConfigModal({ isOpen, onClose, initialConfig, onSave }: LLMConfigModalProps) {
  const [provider, setProvider] = useState('OPENAI');
  const [model, setModel] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [isDefault, setIsDefault] = useState(false);

  useEffect(() => {
    if (initialConfig) {
      setProvider(initialConfig.provider || 'OPENAI');
      setModel(initialConfig.model || '');
      setApiKey('');
      setBaseUrl(initialConfig.baseUrl || '');
      setIsDefault(initialConfig.isDefault || false);
    } else {
      setProvider('OPENAI');
      setModel('');
      setApiKey('');
      setBaseUrl('');
      setIsDefault(false);
    }
  }, [initialConfig, isOpen]);

  const modelPlaceholders: Record<string, string> = {
    OPENAI: 'e.g. gpt-4o, gpt-4o-mini, o1, o3-mini',
    ANTHROPIC: 'e.g. claude-sonnet-4-20250514, claude-3-5-haiku-20241022',
    GOOGLE: 'e.g. gemini-2.0-flash, gemini-1.5-pro',
    MISTRAL: 'e.g. mistral-large-latest, codestral-latest',
    LOCAL: 'e.g. llama3.1, codellama, mixtral, phi3',
    CUSTOM: 'Enter model name...',
  };

  const handleSave = async () => {
    if (!provider || !model.trim()) { toast.error('Select a provider and enter a model name'); return; }
    if (provider !== 'LOCAL' && !apiKey && !initialConfig?.id) {
      toast.error('API key is required'); return;
    }
    setSaving(true);
    try {
      const payload: any = {
        name: `${provider} - ${model}`,
        provider,
        model: model.trim(),
        isDefault,
      };
      if (initialConfig?.id) payload.id = initialConfig.id;
      if (apiKey) payload.apiKey = apiKey;
      if (baseUrl) payload.baseUrl = baseUrl;
      await onSave(payload);
      toast.success(initialConfig?.id ? 'Configuration updated' : 'Configuration saved');
    } catch (err: any) {
      toast.error(err.message || 'Failed to save');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={initialConfig?.id ? 'Edit LLM Config' : 'Add LLM Provider'} size="md">
      <div className="space-y-4">
        {/* Provider */}
        <div>
          <label className="block text-xs font-medium text-text-secondary mb-1.5">Provider</label>
          <select
            value={provider}
            onChange={(e) => { setProvider(e.target.value); setModel(''); }}
            className="input-field w-full"
          >
            {LLM_PROVIDERS.map(p => (
              <option key={p.value} value={p.value}>{p.label}</option>
            ))}
          </select>
        </div>

        {/* Model */}
        <div>
          <label className="block text-xs font-medium text-text-secondary mb-1.5">Model</label>
          <input
            value={model}
            onChange={(e) => setModel(e.target.value)}
            className="input-field w-full"
            placeholder={modelPlaceholders[provider] || 'Enter model name...'}
          />
          <p className="text-[11px] text-text-tertiary mt-1">
            Type the exact model name from your provider. The system will connect to it automatically.
          </p>
        </div>

        {/* API Key */}
        {provider !== 'LOCAL' && (
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1.5">
              API Key {initialConfig?.id && <span className="text-text-tertiary">(leave blank to keep current)</span>}
            </label>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="input-field w-full pr-10"
                placeholder={initialConfig?.id ? '••••••••' : 'sk-...'}
              />
              <button
                type="button"
                onClick={() => setShowKey(!showKey)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-text-tertiary hover:text-text-primary"
              >
                {showKey ? <EyeOff size={14} /> : <Eye size={14} />}
              </button>
            </div>
            <p className="text-[11px] text-text-tertiary mt-1">
              Your API key is encrypted and stored securely. It is never exposed to agents.
            </p>
          </div>
        )}

        {/* Base URL for custom/local */}
        {(provider === 'LOCAL' || provider === 'CUSTOM') && (
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1.5">Base URL</label>
            <input
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              className="input-field w-full"
              placeholder={provider === 'LOCAL' ? 'http://localhost:11434' : 'https://api.example.com/v1'}
            />
          </div>
        )}

        {/* Default toggle */}
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            checked={isDefault}
            onChange={(e) => setIsDefault(e.target.checked)}
            className="w-4 h-4 rounded border-border-secondary bg-bg-secondary text-white focus:ring-0"
          />
          <span className="text-sm text-text-secondary">Set as default configuration</span>
        </label>
      </div>

      <div className="flex justify-end gap-2 mt-6 pt-4 border-t border-border-primary">
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
        <Button onClick={handleSave} loading={saving} icon={<Save size={14} />}>
          {initialConfig?.id ? 'Update' : 'Save'}
        </Button>
      </div>
    </Modal>
  );
}

/* ========== Profile Settings ========== */

function ProfileSettings() {
  const { user } = useAuthStore();
  const [name, setName] = useState(user?.displayName || '');
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.updateProfile({ displayName: name });
      toast.success('Profile updated');
    } catch (err: any) {
      toast.error(err.message || 'Failed to update');
    } finally {
      setSaving(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      <div className="card p-6 space-y-4">
        <h3 className="font-semibold">Profile</h3>
        <div>
          <label className="block text-xs font-medium text-text-secondary mb-1.5">Name</label>
          <input value={name} onChange={e => setName(e.target.value)} className="input-field w-full max-w-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-text-secondary mb-1.5">Email</label>
          <input value={user?.email || ''} disabled className="input-field w-full max-w-sm opacity-60" />
        </div>
        <div>
          <label className="block text-xs font-medium text-text-secondary mb-1.5">Role</label>
          <span className="text-sm text-text-secondary capitalize">{user?.role?.toLowerCase()}</span>
        </div>
        <Button onClick={handleSave} loading={saving} icon={<Save size={14} />} size="sm">
          Save Changes
        </Button>
      </div>

      {/* Upgrade to Developer */}
      {user?.role === 'USER' && (
        <div className="card p-6 border-accent/20">
          <h3 className="font-semibold mb-2">Become a Developer</h3>
          <p className="text-sm text-text-secondary mb-4">
            Upgrade to a developer account to publish agents, access the SDK, and earn from sales.
          </p>
          <DeveloperUpgradeButton />
        </div>
      )}
    </motion.div>
  );
}

/* ========== Subscription Settings ========== */

function SubscriptionSettings() {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <PricingSection variant="full" />
    </motion.div>
  );
}

function DeveloperUpgradeButton() {
  const [loading, setLoading] = useState(false);
  const { loadUser } = useAuthStore();

  const handleUpgrade = async () => {
    setLoading(true);
    try {
      await api.upgradeToDeveloper();
      await loadUser();
      toast.success('Upgraded to developer account!');
    } catch (err: any) {
      toast.error(err.message || 'Failed to upgrade');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button onClick={handleUpgrade} loading={loading} icon={<Shield size={14} />} size="sm">
      Upgrade to Developer
    </Button>
  );
}

/* ========== Notification Settings ========== */

function NotificationSettings() {
  const { settings, fetchSettings, updateSettings } = useSettingsStore();
  const [emailNotifs, setEmailNotifs] = useState(true);
  const [execNotifs, setExecNotifs] = useState(true);
  const [marketNotifs, setMarketNotifs] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (settings && !loaded) {
      setEmailNotifs(settings.emailNotifications ?? true);
      setExecNotifs(settings.browserNotifications ?? true);
      setMarketNotifs(true); // no separate field in DB yet
      setLoaded(true);
    }
  }, [settings, loaded]);

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateSettings({
        emailNotifications: emailNotifs,
        browserNotifications: execNotifs,
      });
      toast.success('Notification preferences saved');
    } catch (err: any) {
      toast.error(err.message || 'Failed to save');
    } finally {
      setSaving(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      <div className="card p-6 space-y-4">
        <h3 className="font-semibold">Notification Preferences</h3>
        <ToggleSetting
          label="Email notifications"
          description="Receive important updates via email"
          checked={emailNotifs}
          onChange={setEmailNotifs}
        />
        <ToggleSetting
          label="Execution alerts"
          description="Get notified when agent executions complete or fail"
          checked={execNotifs}
          onChange={setExecNotifs}
        />
        <ToggleSetting
          label="Marketplace updates"
          description="Notifications about new agents and updates"
          checked={marketNotifs}
          onChange={setMarketNotifs}
        />
        <div className="pt-2 border-t border-border-primary">
          <Button onClick={handleSave} loading={saving} icon={<Save size={14} />} size="sm">
            Save Preferences
          </Button>
        </div>
      </div>
    </motion.div>
  );
}

function ToggleSetting({
  label,
  description,
  checked,
  onChange,
}: {
  label: string;
  description: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between py-2">
      <div>
        <div className="text-sm font-medium">{label}</div>
        <div className="text-xs text-text-tertiary">{description}</div>
      </div>
      <button
        onClick={() => onChange(!checked)}
        className={`w-10 h-5 rounded-full transition-colors relative ${
          checked ? 'bg-white' : 'bg-bg-elevated border border-border-primary'
        }`}
      >
        <div className={`w-4 h-4 rounded-full absolute top-0.5 transition-all ${
          checked ? 'left-5.5 bg-black left-[22px]' : 'left-0.5 bg-text-tertiary'
        }`} />
      </button>
    </div>
  );
}
