'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { motion } from 'framer-motion';
import { ShoppingCart, CheckCircle2, ArrowLeft, Loader2, Shield } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Loading } from '@/components/common/Loading';
import { api } from '@/lib/api';
import { formatPrice } from '@/lib/utils';
import Link from 'next/link';
import toast from 'react-hot-toast';

export default function CheckoutPage() {
  const params = useParams();
  const router = useRouter();
  const agentId = params.id as string;

  const [agent, setAgent] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    const fetchAgent = async () => {
      try {
        const res = await api.agents.getById(agentId);
        setAgent(res.data);
      } catch {
        toast.error('Agent not found');
        router.push('/marketplace');
      } finally {
        setLoading(false);
      }
    };
    fetchAgent();

    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('success') === 'true') {
      setSuccess(true);
    }
  }, [agentId, router]);

  const handleCheckout = async () => {
    setProcessing(true);
    try {
      const res = await api.payments.createCheckout({
        agentId,
        successUrl: `${window.location.origin}/checkout/${agentId}?success=true`,
        cancelUrl: window.location.href,
      });
      if (res.data?.url) {
        window.location.href = res.data.url;
      }
    } catch (err: any) {
      toast.error(err.message || 'Checkout failed');
    } finally {
      setProcessing(false);
    }
  };

  if (loading) return <Loading />;
  if (!agent) return null;

  if (success) {
    return (
      <div className="max-w-lg mx-auto mt-20 text-center">
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', stiffness: 200, damping: 20 }}
        >
          <CheckCircle2 size={64} className="text-success mx-auto mb-6" />
        </motion.div>
        <h1 className="text-2xl font-bold mb-2">Purchase Complete!</h1>
        <p className="text-text-secondary mb-6">
          You now have access to <span className="font-semibold text-text-primary">{agent.name}</span>.
        </p>
        <div className="flex items-center justify-center gap-3">
          <Link href={`/workspace?agents=${agentId}`}>
            <Button icon={<ShoppingCart size={16} />}>Run Agent</Button>
          </Link>
          <Link href="/dashboard">
            <Button variant="secondary">Dashboard</Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-lg mx-auto mt-10 space-y-6">
      <Link href={`/marketplace/${agent.slug || agentId}`} className="inline-flex items-center gap-2 text-sm text-text-tertiary hover:text-text-primary transition-colors">
        <ArrowLeft size={16} />
        Back to agent
      </Link>

      <div className="card p-6 space-y-6">
        <h1 className="text-xl font-bold">Checkout</h1>

        {/* Agent summary */}
        <div className="flex items-center gap-4 p-4 bg-bg-secondary rounded-xl">
          <div className="w-14 h-14 rounded-xl bg-bg-elevated flex items-center justify-center text-text-tertiary">
            <ShoppingCart size={24} />
          </div>
          <div className="flex-1">
            <div className="font-semibold">{agent.name}</div>
            <div className="text-sm text-text-secondary">{agent.category}</div>
          </div>
          <div className="text-xl font-bold">{formatPrice(agent.price)}</div>
        </div>

        {/* Order summary */}
        <div className="space-y-3 border-t border-border-primary pt-4">
          <div className="flex items-center justify-between text-sm">
            <span className="text-text-secondary">Agent license</span>
            <span>{formatPrice(agent.price)}</span>
          </div>
          {agent.pricingModel === 'SUBSCRIPTION' && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-text-secondary">Billing</span>
              <span>Monthly</span>
            </div>
          )}
          <div className="flex items-center justify-between text-sm border-t border-border-primary pt-3">
            <span className="font-semibold">Total</span>
            <span className="font-bold text-lg">{formatPrice(agent.price)}</span>
          </div>
        </div>

        <Button
          className="w-full"
          size="lg"
          onClick={handleCheckout}
          loading={processing}
          icon={<ShoppingCart size={16} />}
        >
          Proceed to Payment
        </Button>

        <div className="flex items-center justify-center gap-2 text-xs text-text-tertiary">
          <Shield size={12} />
          Secure checkout powered by Stripe
        </div>
      </div>
    </div>
  );
}
