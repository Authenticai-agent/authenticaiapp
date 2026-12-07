import React from 'react';
import { ArrowLeft } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui';

const AirDetective: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800">
      {/* Header */}
      <div className="bg-slate-900/50 border-b border-slate-700 p-4">
        <div className="max-w-7xl mx-auto flex items-center gap-4">
          <Button variant="ghost" size="sm"
            onClick={() => navigate(-1)}>
            <ArrowLeft className="w-5 h-5" />
            Back
          </Button>
          <h1 className="text-xl font-bold text-white">🔍 AirDetective</h1>
        </div>
      </div>

      {/* Game iframe - loads the complete standalone HTML game */}
      <iframe
        src="/air-detective.html"
        title="AirDetective Game"
        className="w-full"
        style={{ height: 'calc(100vh - 73px)', border: 'none' }}
      />
    </div>
  );
};

export default AirDetective;
