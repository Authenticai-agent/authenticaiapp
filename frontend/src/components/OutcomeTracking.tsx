import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { Button, Input, Label, Textarea, Dialog, DialogContent, DialogTitle } from './ui';

interface OutcomeTrackingProps {
  onClose: () => void;
}

const OutcomeTracking: React.FC<OutcomeTrackingProps> = ({ onClose }) => {
  const [eventType, setEventType] = useState<'flare_up_prevented' | 'symptom_reduced' | 'medication_avoided'>('flare_up_prevented');
  const [preventionMethod, setPreventionMethod] = useState('');
  const [severityBefore, setSeverityBefore] = useState(5);
  const [severityAfter, setSeverityAfter] = useState(2);
  const [timeSaved, setTimeSaved] = useState(0);
  const [costSaved, setCostSaved] = useState(0);
  const [userNotes, setUserNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!preventionMethod.trim()) {
      toast.error('Please describe what helped prevent the issue');
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await fetch('/api/v1/outcome-tracking', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          event_type: eventType,
          prevention_method: preventionMethod.trim(),
          severity_before: severityBefore,
          severity_after: severityAfter,
          time_saved_minutes: timeSaved,
          cost_saved_cents: costSaved * 100, // Convert to cents
          user_notes: userNotes.trim(),
          verified: false
        }),
      });

      if (response.ok) {
        toast.success('🎉 Thank you for sharing your success! This helps us improve our recommendations.');
        onClose();
      } else {
        throw new Error('Failed to submit outcome');
      }
    } catch (error) {
      console.error('Outcome tracking error:', error);
      toast.error('Failed to submit outcome. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const getEventTypeIcon = () => {
    switch (eventType) {
      case 'flare_up_prevented': return '🛡️';
      case 'symptom_reduced': return '📉';
      case 'medication_avoided': return '💊';
      default: return '✅';
    }
  };


  return (
    <Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>
        <DialogContent hideClose className="max-w-md p-0">
        <div className="p-6">
          <div className="flex justify-between items-center mb-4">
            <DialogTitle>
              {getEventTypeIcon()} Share Your Success Story
            </DialogTitle>
            <Button variant="ghost" size="icon"
              onClick={onClose}>
              ✕
            </Button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label>
                What happened?
              </Label>
              <div className="space-y-2">
                {[
                  { value: 'flare_up_prevented', label: '🛡️ Prevented a flare-up', desc: 'I avoided a breathing problem' },
                  { value: 'symptom_reduced', label: '📉 Reduced symptoms', desc: 'I felt better after following advice' },
                  { value: 'medication_avoided', label: '💊 Avoided medication', desc: 'I didn\'t need my rescue inhaler' }
                ].map((type) => (
                  <Button variant="tile" aria-pressed={eventType === type.value} className="w-full flex-col items-start gap-0 p-3"
                    key={type.value}
                    type="button"
                    onClick={() => setEventType(type.value as any)}
                  >
                    <div className="font-medium text-sm">{type.label}</div>
                    <div className="text-xs text-gray-500">{type.desc}</div>
                  </Button>
                ))}
              </div>
            </div>

            <div>
              <Label>
                What helped you? *
              </Label>
              <Input
                type="text"
                value={preventionMethod}
                onChange={(e) => setPreventionMethod(e.target.value)}
                placeholder="e.g., Used air purifier, stayed indoors, took medication early"
                className="w-full"
                maxLength={255}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>
                  Severity Before (1-10)
                </Label>
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={severityBefore}
                  onChange={(e) => setSeverityBefore(parseInt(e.target.value))}
                  className="w-full"
                />
                <div className="text-center text-sm text-gray-600">{severityBefore}</div>
              </div>
              <div>
                <Label>
                  Severity After (1-10)
                </Label>
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={severityAfter}
                  onChange={(e) => setSeverityAfter(parseInt(e.target.value))}
                  className="w-full"
                />
                <div className="text-center text-sm text-gray-600">{severityAfter}</div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>
                  Time Saved (minutes)
                </Label>
                <Input
                  type="number"
                  min="0"
                  value={timeSaved}
                  onChange={(e) => setTimeSaved(parseInt(e.target.value) || 0)}
                  placeholder="0"
                  className="w-full"
                />
              </div>
              <div>
                <Label>
                  Cost Saved ($)
                </Label>
                <Input
                  type="number"
                  min="0"
                  step="0.01"
                  value={costSaved}
                  onChange={(e) => setCostSaved(parseFloat(e.target.value) || 0)}
                  placeholder="0.00"
                  className="w-full"
                />
              </div>
            </div>

            <div>
              <Label>
                Additional Notes (optional)
              </Label>
              <Textarea
                value={userNotes}
                onChange={(e) => setUserNotes(e.target.value)}
                placeholder="Tell us more about what happened..."
                rows={3}
                className="w-full"
                maxLength={500}
              />
              <div className="text-xs text-gray-500 mt-1">
                {userNotes.length}/500 characters
              </div>
            </div>

            <div className="flex space-x-3 pt-4">
              <Button variant="secondary"
                type="button"
                onClick={onClose}
                className="flex-1"
              >
                Cancel
              </Button>
              <Button className="flex-1"
                type="submit"
                disabled={isSubmitting || !preventionMethod.trim()}
              >
                {isSubmitting ? 'Submitting...' : 'Share Success'}
              </Button>
            </div>
          </form>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default OutcomeTracking;
