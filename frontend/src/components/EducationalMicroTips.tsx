import React, { useState } from 'react';
import { ChevronLeft, ChevronRight, Lightbulb } from 'lucide-react';
import { Button, Card } from './ui';

/**
 * "Did you know" facts. Each one is taken from the page it links to, and
 * says no more than that page does. Add a fact only with its source.
 */
export interface SourcedFact {
  text: string;
  source: string;
  url: string;
}

export const SOURCED_FACTS: SourcedFact[] = [
  {
    text: 'EPA studies found about a dozen common organic pollutants at levels 2 to 5 times higher inside homes than outside.',
    source: 'US EPA, The Inside Story: A Guide to Indoor Air Quality',
    url: 'https://www.epa.gov/indoor-air-quality-iaq/inside-story-guide-indoor-air-quality',
  },
  {
    text: 'People spend about 90 percent of their time indoors.',
    source: 'US EPA, The Inside Story: A Guide to Indoor Air Quality',
    url: 'https://www.epa.gov/indoor-air-quality-iaq/inside-story-guide-indoor-air-quality',
  },
  {
    text: 'In homes with gas stoves, kerosene heaters or unvented gas space heaters, indoor nitrogen dioxide often exceeds the level outside.',
    source: 'US EPA, The Inside Story: A Guide to Indoor Air Quality',
    url: 'https://www.epa.gov/indoor-air-quality-iaq/inside-story-guide-indoor-air-quality',
  },
  {
    text: 'A HEPA filter can in theory remove at least 99.97% of particles 0.3 microns across, the size that is hardest to catch.',
    source: 'US EPA, What is a HEPA filter?',
    url: 'https://www.epa.gov/indoor-air-quality-iaq/what-hepa-filter-1',
  },
  {
    text: 'An N95 respirator filters at least 95% of airborne particles. It is not resistant to oil.',
    source: 'CDC NIOSH, Filtering Facepiece Respirators',
    url: 'https://www.cdc.gov/niosh/ppe/respirators/ffr.html',
  },
  {
    text: 'Radon is the second leading cause of lung cancer, and the first among non-smokers. EPA estimates it causes about 21,000 lung cancer deaths a year.',
    source: 'US EPA, Health Risk of Radon',
    url: 'https://www.epa.gov/radon/health-risk-radon',
  },
  {
    text: 'Keep indoor humidity below 60 percent, ideally between 30 and 50 percent, to keep mold from growing.',
    source: 'US EPA, A Brief Guide to Mold, Moisture and Your Home',
    url: 'https://www.epa.gov/mold/brief-guide-mold-moisture-and-your-home',
  },
  {
    text: 'If wet materials are dried within 24 to 48 hours of a leak or spill, mold will not grow in most cases.',
    source: 'US EPA, A Brief Guide to Mold, Moisture and Your Home',
    url: 'https://www.epa.gov/mold/brief-guide-mold-moisture-and-your-home',
  },
  {
    text: 'Ground-level ozone is not emitted directly. It forms when nitrogen oxides and volatile organic compounds react in sunlight, so it peaks on hot, sunny days in cities.',
    source: 'US EPA, Ground-level Ozone Basics',
    url: 'https://www.epa.gov/ground-level-ozone-pollution/ground-level-ozone-basics',
  },
  {
    text: 'Ozone generators sold as air cleaners are generally ineffective at removing indoor pollutants when kept within public health limits.',
    source: 'US EPA, Ozone Generators that are Sold as Air Cleaners',
    url: 'https://www.epa.gov/indoor-air-quality-iaq/ozone-generators-are-sold-air-cleaners',
  },
  {
    text: 'Carbon monoxide has no smell or color. Headache, dizziness, weakness, upset stomach, vomiting, chest pain and confusion are the most common symptoms of poisoning.',
    source: 'CDC, Carbon Monoxide Poisoning Basics',
    url: 'https://www.cdc.gov/carbon-monoxide/about/index.html',
  },
  {
    text: 'Particle pollution is the main part of wildfire smoke and its principal threat to health.',
    source: 'US EPA, Why Wildfire Smoke is a Health Concern',
    url: 'https://www.epa.gov/wildfire-smoke-course/why-wildfire-smoke-health-concern',
  },
  {
    text: 'Outdoor air pollution caused an estimated 4.2 million premature deaths worldwide in 2019.',
    source: 'WHO, Ambient (outdoor) air pollution fact sheet',
    url: 'https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health',
  },
  {
    text: "WHO's 2021 guideline for fine particles (PM2.5) is an annual average of 5 µg/m³. Almost everyone, 99% of people, breathes air above WHO limits.",
    source: 'WHO, Billions of people still breathe unhealthy air (2022)',
    url: 'https://www.who.int/news/item/04-04-2022-billions-of-people-still-breathe-unhealthy-air-new-who-data',
  },
  {
    text: 'Across 60 North American stations from 1990 to 2018, pollen seasons grew about 20 days longer and pollen concentrations rose 21%.',
    source: 'Anderegg et al., PNAS 2021',
    url: 'https://doi.org/10.1073/pnas.2013284118',
  },
];

// Start on a different fact each day, the same one all day.
const dayIndex = () => {
  const now = new Date();
  return Math.floor((now.getTime() - new Date(now.getFullYear(), 0, 0).getTime()) / 864e5) % SOURCED_FACTS.length;
};

const EducationalMicroTips: React.FC = () => {
  const [index, setIndex] = useState(dayIndex);
  const fact = SOURCED_FACTS[index];
  const step = (d: number) => setIndex(i => (i + d + SOURCED_FACTS.length) % SOURCED_FACTS.length);

  return (
    <Card className="flex h-full flex-col p-6">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="m-0 flex items-center gap-2 text-lg font-semibold tracking-tight text-foreground">
          <Lightbulb className="h-5 w-5 text-gold" aria-hidden />
          Did you know?
        </h3>
        <div className="flex items-center gap-1">
          <Button variant="ghost" size="icon" onClick={() => step(-1)} aria-label="Previous fact">
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="w-12 text-center text-xs tabular-nums text-muted-foreground">
            {index + 1} / {SOURCED_FACTS.length}
          </span>
          <Button variant="ghost" size="icon" onClick={() => step(1)} aria-label="Next fact">
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
      <p className="m-0 text-sm leading-relaxed text-foreground" aria-live="polite">{fact.text}</p>
      <p className="m-0 mt-auto pt-4 text-xs text-muted-foreground">
        Source:{' '}
        <a href={fact.url} target="_blank" rel="noopener noreferrer" className="underline underline-offset-4 hover:text-foreground">
          {fact.source}
        </a>
      </p>
    </Card>
  );
};

export default EducationalMicroTips;
