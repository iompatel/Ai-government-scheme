import React, { useState, useEffect, useRef } from 'react';
import { Mic, ArrowRight } from 'lucide-react';
import { Language } from '../types';

interface SiriMicProps {
  lang: Language;
  onTranscript: (text: string) => void;
  isProcessing: boolean;
}

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  [index: number]: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: { length: number; [index: number]: SpeechRecognitionResultLike };
}

interface SpeechRecognitionErrorLike {
  error: string;
}

interface SpeechRecognitionLike {
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  lang: string;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onend: (() => void) | null;
  onerror: ((event: SpeechRecognitionErrorLike) => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

interface SpeechWindow extends Window {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
}

const EXAMPLES: Record<Language, string[]> = {
  'gu-IN': [
    'હું ગુજરાતનો ખેડૂત છું, મારી પાસે 3 વીઘા જમીન છે અને ટેક્સ નથી ભરતો',
    'હું ગુજરાતનો વિદ્યાર્થી છું, ઘરની આવક 3 લાખ છે',
    'મારી પાસે રાજસ્થાનમાં 3 બીઘા જમીન છે',
  ],
  'hi-IN': [
    'मैं राजस्थान का किसान हूँ, मेरे पास 3 बीघा जमीन है',
    'मैं गुजरात से हूँ, परिवार की आय 2 लाख है और टैक्स नहीं भरते',
    'मेरी बेटी की पढ़ाई के लिए कोई सरकारी योजना बताइए',
  ],
  'en-IN': [
    'I am a small farmer in Gujarat with 3 vigha of land and I do not pay income tax',
    'I am a student from Gujarat with family income of 2.5 lakh looking for a scholarship',
    'I have 3 bigha of agricultural land in Rajasthan',
  ],
};

const EXAMPLE_LABELS: Record<Language, string[]> = {
  'en-IN': ['Small farmer in Gujarat', 'Student seeking support', 'Land in Rajasthan'],
  'hi-IN': ['राजस्थान का किसान', 'कम आय वाला परिवार', 'बेटी की पढ़ाई'],
  'gu-IN': ['ગુજરાતનો ખેડૂત', 'ગુજરાતનો વિદ્યાર્થી', 'રાજસ્થાનમાં જમીન'],
};

export const SiriMic: React.FC<SiriMicProps> = ({ lang, onTranscript, isProcessing }) => {
  const [isListening, setIsListening] = useState(false);
  const [text, setText] = useState('');
  const [micNotice, setMicNotice] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const finalRef = useRef('');
  const textRef = useRef('');

  useEffect(() => {
    textRef.current = text;
  }, [text]);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const speechWindow = window as SpeechWindow;
    const SpeechRecognition =
      speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      recognitionRef.current = null;
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.lang = lang;

    recognition.onresult = (event: SpeechRecognitionEventLike) => {
      let finalText = '';
      let interimText = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const chunk = event.results[i][0].transcript;
        if (event.results[i].isFinal) finalText += chunk;
        else interimText += chunk;
      }
      if (finalText) finalRef.current = finalText;
      const nextText = finalText || interimText;
      textRef.current = nextText;
      setText(nextText);
    };

    recognition.onend = () => {
      setIsListening(false);
      const spoken = (finalRef.current || textRef.current || '').trim();
      if (spoken) onTranscript(spoken);
    };

    const ERR_TEXT: Record<string, string> = {
      'no-speech': "Couldn't hear anything. Move closer to the microphone and try again.",
      'not-allowed': 'Microphone access was blocked. Allow the microphone in your browser settings.',
      'service-not-allowed': 'Microphone access was blocked. Allow the microphone in your browser settings.',
      'language-not-supported': 'This language is not supported by your browser. Type your answer below instead.',
      network: 'The speech service needs an internet connection. Type your answer below instead.',
      aborted: '',
    };
    recognition.onerror = (ev: SpeechRecognitionErrorLike) => {
      setIsListening(false);
      const text = ERR_TEXT[ev?.error] || "Couldn't hear anything. Please try again, or type below.";
      if (text) setMicNotice(text);
    };

    recognitionRef.current = recognition;
    return () => {
      try {
        recognition.abort();
      } catch {}
    };
  }, [lang, onTranscript]);

  const toggleListening = () => {
    if (isProcessing) return;
    setMicNotice(null);

    if (!recognitionRef.current) {
      setMicNotice('Voice input is not supported in this browser — please type your situation below.');
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }

    finalRef.current = '';
    setText('');
    recognitionRef.current.lang = lang;
    try {
      recognitionRef.current.start();
      setIsListening(true);
    } catch {
      setIsListening(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (text.trim() && !isProcessing) onTranscript(text.trim());
  };

  const listeningLabel = lang === 'gu-IN' ? 'સાંભળી રહ્યા છીએ…' : lang === 'hi-IN' ? 'सुन रहे हैं…' : 'Listening…';

  return (
    <div className="w-full">
      <div className="flex items-start justify-between gap-4 mb-5">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-brand-700">Start your check</p>
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-950 mt-1">Tell us about your situation</h2>
          <p className="text-sm text-slate-600 mt-1.5">Use your own words. You can speak or type in any supported language.</p>
        </div>

        <div className="relative shrink-0">
          {isListening && (
            <>
              <span className="absolute inset-0 rounded-xl bg-brand-400/40 mic-ring" />
              <span className="absolute inset-0 rounded-xl bg-brand-400/40 mic-ring" style={{ animationDelay: '0.8s' }} />
            </>
          )}
          <button
            type="button"
            onClick={toggleListening}
            aria-label={isListening ? 'Stop listening' : 'Start speaking'}
            className={`relative min-w-12 h-12 px-3 rounded-xl flex items-center justify-center gap-2 text-white transition-colors shadow-card active:scale-[0.98] ${
              isListening ? 'bg-rose-600 hover:bg-rose-700' : 'bg-brand-600 hover:bg-brand-700'
            }`}
          >
            <Mic className="w-5 h-5" />
            <span className="hidden sm:inline text-sm font-semibold">{isListening ? 'Stop' : 'Speak'}</span>
          </button>
        </div>
      </div>

      <p className="text-sm text-slate-600 mb-3 flex items-center gap-2 min-h-5" aria-live="polite">
        {isListening ? (
          <>
            <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
            {listeningLabel}
          </>
        ) : isProcessing ? (
          'Working on it…'
        ) : (
          'Type below, or use the microphone'
        )}
      </p>

      {micNotice && (
        <p className="mb-4 text-sm text-amber-900 bg-amber-50 border border-amber-200 rounded-xl px-3.5 py-2.5">
          {micNotice}
        </p>
      )}

      {/* Typed input */}
      <form onSubmit={handleSubmit} className="w-full">
        <label htmlFor="situation" className="sr-only">
          Describe your situation
        </label>
        <textarea
          id="situation"
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={
            lang === 'gu-IN'
              ? 'ઉદાહરણ: હું ગુજરાતનો ખેડૂત છું, મારી પાસે 3 વીઘા જમીન છે…'
              : lang === 'hi-IN'
              ? 'उदाहरण: मैं किसान हूँ, मेरे पास 3 बीघा जमीन है…'
              : 'e.g. I am a farmer in Gujarat with 3 vigha of land…'
          }
          className="w-full rounded-xl bg-[#FBFCFA] border border-slate-300 p-4 text-base leading-relaxed text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500 resize-none"
        />
        <div className="flex justify-end mt-3">
          <button
            type="submit"
            disabled={!text.trim() || isProcessing}
            className="min-h-11 inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400 disabled:opacity-100 text-white text-sm font-semibold transition-colors"
          >
            {isProcessing ? 'Checking…' : 'Continue'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </form>

      {/* Worked examples */}
      <div className="w-full mt-6 pt-5 border-t border-slate-100">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">Or try an example</p>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES[lang].map((example, i) => (
            <button
              key={i}
              type="button"
              disabled={isProcessing}
              onClick={() => {
                setText(example);
                onTranscript(example);
              }}
              className="min-h-10 text-sm font-medium text-slate-700 bg-slate-50 hover:bg-brand-50 hover:text-brand-800 disabled:opacity-50 px-3.5 py-2 rounded-full border border-slate-200 text-left transition-colors"
            >
              {EXAMPLE_LABELS[lang][i]}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
