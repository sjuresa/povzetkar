import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { X, GitBranch, History, Map, Loader2 } from 'lucide-react';
import { useSystemMetadata } from '../../hooks/useSystemMetadata';
import { formatDay } from '../../util/format';
import { asNews } from '../../utils/news';

export interface SystemMetadataData {
  readonly version: string;
  readonly environment: string;
  readonly status: string;
  /** ISO date; null while the running version is not released. */
  readonly releaseDate: string | null;
}

interface SystemMetadataProps {
  readonly isOpen: boolean;
  readonly onClose: () => void;
  readonly initialTab?: 'changelog' | 'roadmap';
}

interface RoadmapPhase {
  readonly title: string;
  readonly desc: string;
}

export function SystemMetadata({ isOpen, onClose, initialTab = 'changelog' }: SystemMetadataProps) {
  const { t, i18n } = useTranslation();
  const [activeTab, setActiveTab] = useState<'changelog' | 'roadmap'>(initialTab);

  const news = asNews(t('system.news', { returnObjects: true }));
  const roadmapPhasesRaw = t('system.roadmap_phases', { returnObjects: true });

  const roadmapPhases = Array.isArray(roadmapPhasesRaw) ? (roadmapPhasesRaw as RoadmapPhase[]) : [];

  // Sync tab when opening or prop changes
  useEffect(() => {
    if (isOpen) {
      setActiveTab(initialTab);
    }
  }, [isOpen, initialTab]);

  const { data: metadata, isLoading } = useSystemMetadata({
    enabled: isOpen,
  });

  if (!isOpen) return null;

  const loadingIcon = <Loader2 className="inline w-3 h-3 animate-spin text-[var(--color-action-primary)]"  strokeWidth={1.5}/>;
  const statusKey = metadata?.status
    ? `system.status_${metadata.status.toLowerCase()}`
    : 'system.status_active_evolution';

  const isStatusActive = metadata?.status?.toUpperCase() === 'ACTIVE_EVOLUTION';

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 md:p-8 animate-in fade-in duration-300">
      <div 
        className="absolute inset-0 bg-[var(--color-background-base)]/80 backdrop-blur-xl cursor-default" 
        onClick={onClose}
        onKeyDown={(e) => { if (e.key === 'Escape' || e.key === 'Enter') onClose(); }}
        role="button"
        tabIndex={0}
        aria-label={t('common.close')} 
      />
      
      <div className="relative w-full max-w-4xl max-h-[90vh] bg-[var(--color-background-alt)] border-4 border-black shadow-[32px_32px_0px_rgba(0,0,0,0.2)] flex flex-col overflow-hidden italic">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b-4 border-black bg-[var(--color-surface-deep)]">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-[var(--color-action-primary)] flex items-center justify-center shadow-[4px_4px_0px_black]">
              <GitBranch className="text-[var(--color-action-primary-text)] w-6 h-6"  strokeWidth={1.5}/>
            </div>
            <div>
              <h2 className="text-2xl font-black uppercase tracking-tighter">{t('system.title')}</h2>
              <div className="flex items-center gap-3">
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--color-text-secondary)]">
                  {t('system.version')}: <span className="text-[var(--color-text-primary)]">
                    {isLoading ? loadingIcon : metadata?.version || 'N/A'}
                  </span>
                </span>
                <div className="w-1 h-1 rounded-full bg-[var(--color-border-subtle)]" />
                <span className="text-[10px] font-bold uppercase tracking-widest text-[var(--color-text-secondary)]">
                  {t('system.status')}: <span className={isStatusActive ? 'text-[var(--color-status-success)]' : 'text-[var(--color-status-warning)]'}>
                    {isLoading ? loadingIcon : t(statusKey)}
                  </span>
                </span>
              </div>
            </div>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-black hover:text-white transition-colors border-2 border-transparent" aria-label={t('common.close')}>
            <X className="w-6 h-6"  strokeWidth={1.5}/>
          </button>
        </div>

        {/* Tabs - ARIA Pattern Implementation */}
        <div 
          className="flex border-b-4 border-black bg-[var(--color-background-base)]"
          role="tablist"
          aria-label={t('system.title')}
        >
          <button 
            id="tab-changelog"
            role="tab"
            aria-selected={activeTab === 'changelog'}
            aria-controls="panel-changelog"
            onClick={() => setActiveTab('changelog')}
            className={`flex-1 p-4 flex flex-col items-center justify-center gap-1 font-black uppercase tracking-widest text-[10px] transition-all border-b-4 ${activeTab === 'changelog' ? 'border-[var(--color-action-primary)] bg-black text-white' : 'border-transparent hover:bg-[var(--color-surface-deep)] text-[var(--color-text-secondary)]'}`}
          >
            <History className="w-4 h-4"  strokeWidth={1.5}/>
            {t('system.tabs.changelog')}
          </button>
          <button 
            id="tab-roadmap"
            role="tab"
            aria-selected={activeTab === 'roadmap'}
            aria-controls="panel-roadmap"
            onClick={() => setActiveTab('roadmap')}
            className={`flex-1 p-4 flex flex-col items-center justify-center gap-1 font-black uppercase tracking-widest text-[10px] transition-all border-b-4 ${activeTab === 'roadmap' ? 'border-[var(--color-action-primary)] bg-black text-white' : 'border-transparent hover:bg-[var(--color-surface-deep)] text-[var(--color-text-secondary)]'}`}
          >
            <Map className="w-4 h-4"  strokeWidth={1.5}/>
            {t('system.tabs.roadmap')}
          </button>
        </div>

        {/* Content Area - ARIA Pattern Implementation */}
        <div className="flex-1 overflow-y-auto p-6 md:p-12 bg-[var(--color-background-alt)] custom-scrollbar">
          <div 
            id="panel-changelog" 
            role="tabpanel" 
            aria-labelledby="tab-changelog" 
            className={activeTab === 'changelog' ? 'block' : 'hidden'}
          >
            <div className="space-y-12">
              <div className="space-y-8">
                <h3 className="text-2xl font-black uppercase tracking-tight flex items-center gap-3">
                  <div className="w-3 h-8 bg-[var(--color-action-primary)]" />
                  {t('system.changelog.title')}
                </h3>
                
                <div className="space-y-12">
                  {news.map((release, idx) => (
                    <div key={release.version} data-testid="news-release" className={`relative pl-8 border-l-4 ${idx === 0 ? 'border-[var(--color-action-primary)]' : 'border-black opacity-80'}`}>
                      <div className={`absolute top-0 -left-[10px] w-4 h-4 shadow-[4px_4px_0px_black] ${idx === 0 ? 'bg-[var(--color-action-primary)]' : 'bg-black'}`} />
                      <div className="space-y-4">
                        <h4 className="text-xs font-bold text-[var(--color-text-secondary)]">
                          {release.date ? `${release.version} · ${formatDay(release.date, i18n.language)}` : release.version}
                        </h4>
                        {release.items.map((item) => (
                          <div key={item.title} className="space-y-1">
                            <h5 className="text-xl font-black tracking-tight">{item.title}</h5>
                            <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed max-w-2xl">{item.desc}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div 
            id="panel-roadmap" 
            role="tabpanel" 
            aria-labelledby="tab-roadmap" 
            className={activeTab === 'roadmap' ? 'block' : 'hidden'}
          >
            <div className="space-y-12">
               <div className="space-y-8">
                <h3 className="text-2xl font-black uppercase tracking-tight flex items-center gap-3">
                  <div className="w-3 h-8 bg-[var(--color-status-warning)]" />
                  {t('system.roadmap.title')}
                </h3>
                
                <div className="relative pl-12 border-l-4 border-black space-y-20">
                  {roadmapPhases.map((phase, idx) => (
                    <div key={idx} className={`relative ${idx > 1 ? 'opacity-40' : ''}`}>
                      <span className={`absolute -left-[60px] top-0 w-8 h-8 bg-white text-black border-4 border-black flex items-center justify-center font-black text-xs ${idx === 0 ? 'shadow-[4px_4px_0px_var(--color-action-primary)]' : ''}`}>0{idx + 1}</span>
                      <div className="space-y-3">
                        <h4 className="text-sm font-black uppercase tracking-widest text-[var(--color-action-primary)]">{phase.title}</h4>
                        <p className="text-lg font-medium text-[var(--color-text-secondary)] leading-relaxed max-w-2xl">{phase.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t-4 border-black bg-[var(--color-surface-deep)] flex items-center justify-end">
          <button 
            onClick={onClose}
            className="px-8 py-3 bg-black text-white font-black uppercase tracking-widest text-xs hover:bg-[var(--color-action-primary)] hover:text-[var(--color-action-primary-text)] transition-all shadow-[4px_4px_0px_rgba(0,0,0,0.1)]"
          >
            {t('system.footer.close')}
          </button>
        </div>
      </div>
    </div>
  );
}
