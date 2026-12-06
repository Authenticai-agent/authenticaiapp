import React, { useState, useEffect } from 'react';
import { LightBulbIcon, ArrowRightIcon, ArrowLeftIcon } from '@heroicons/react/24/outline';

const microTips = [
  "The US EPA says indoor levels of some pollutants are often 2 to 5 times higher than outdoor levels.",
  "Ozone levels peak between 2-6 PM on sunny days due to sunlight-driven chemical reactions.",
  "Humidity above 60% makes pollen grains swell and burst, releasing more allergens into the air.",
  "HEPA filters remove 99.97% of particles 0.3 microns or larger, including most allergens and pollutants.",
  "N95 respirators are certified by NIOSH to filter at least 95% of 0.3-micron test particles when they fit well.",
  "Pollen counts are highest in early morning (5-10 AM) when plants release their pollen.",
  "Air purifiers work best in rooms smaller than their rated square footage for maximum efficiency.",
  "Winter inversions trap pollution near ground level, making air quality worse on cold, calm days.",
  "UV radiation breaks down ozone at night, which is why ozone levels drop after sunset.",
  "Opening windows during low-pollution hours (early morning) can refresh indoor air naturally.",
  "Air quality apps use satellite data combined with ground sensors for hyperlocal accuracy.",
  "Humidity below 30% dries out airways, making you more susceptible to respiratory infections.",
  "Thunderstorms can increase asthma attacks by breaking pollen into smaller, more irritating particles.",
  "Mold spores can trigger asthma attacks and thrive in humidity levels above 50%.",
  "Particulate matter can cross the blood-brain barrier and has been linked to cognitive decline.",
  "Air purifiers with activated carbon filters remove odors and VOCs that HEPA filters miss.",
  "Indoor humidity should be kept between 30-50% to minimize both mold and dust mites.",
  "Vitamin C supplements may help protect lungs from ozone damage during exercise.",
  "Ultrafine particles (smaller than PM2.5) can enter the bloodstream directly through the lungs.",
  "Birch, oak, and ragweed are among the most allergenic pollen types in North America.",
  "Ozone at ground level is harmful, but in the stratosphere it protects us from UV radiation.",
  "WHO estimates that outdoor air pollution caused 4.2 million premature deaths worldwide in 2019.",
  "Air quality tends to be worse on hot, sunny, windless days due to photochemical reactions.",
  "Nitrogen dioxide (NO₂) can increase susceptibility to respiratory infections.",
  "Air purifiers should run continuously for best results, not just when you're home.",
  "Sulfur dioxide (SO₂) from coal burning can trigger asthma attacks within minutes.",
  "Carbon monoxide (CO) is odorless and can cause headaches, dizziness, and confusion.",
  "Washing bedding weekly in hot water (130°F) kills dust mites and removes allergens.",
  "Ozone generators marketed as air purifiers can actually worsen indoor air quality.",
  "Ionizers can produce ozone as a byproduct, which may irritate lungs.",
  "Peak pollen times vary by plant: trees (spring), grasses (summer), weeds (fall).",
  "Formaldehyde from furniture and building materials can off-gas for months.",
  "Air pollution is linked to increased risk of heart attacks and strokes.",
  "Benzene exposure from traffic increases leukemia risk in children.",
  "Dust mites are most active in warm, humid conditions (70-80°F, 70-80% humidity).",
  "Air pollution reduces the effectiveness of antibiotics by damaging lung tissue.",
  "Cooking odors can linger for hours and contain harmful particles.",
  "Pollen grains can survive for years in dry conditions.",
  "Mold releases mycotoxins that can cause respiratory and neurological symptoms.",
  "Air purifiers with UV-C light can kill airborne bacteria and viruses.",
  "Air pollution reduces visibility by scattering light particles.",
  "Radon gas from soil can accumulate indoors and cause lung cancer.",
  "A 2016 World Bank report put the global welfare cost of air pollution deaths at about $5 trillion for 2013.",
  "Pollen allergies can develop at any age, even if you've never had them before.",
  "Air quality monitoring networks use thousands of sensors worldwide for real-time data.",
  "Air pollution particles can carry bacteria and viruses, increasing infection risk.",
  "A 2021 PNAS study found North American pollen seasons started up to 20 days earlier in 2018 than in 1990.",
  "Ventilation systems should be inspected and cleaned annually.",
  "Air quality in schools affects student test scores and attendance rates.",
  "Air pollution is worse near industrial areas, highways, and airports.",
  "Pollen can trigger asthma symptoms even in people without pollen allergies.",
  "Air purifiers should be placed away from walls and corners for optimal air circulation.",
  "Traffic pollution peaks during rush hours (7-9 AM and 4-7 PM) on weekdays.",
  "Indoor humidity above 60% promotes mold growth, which can start within 24-48 hours.",
  "Air pollution reduces athletic performance by decreasing oxygen delivery to muscles.",
  "Pollen grains have unique shapes that help identify the plant species under a microscope.",
  "Wildfire smoke contains PM2.5, carbon monoxide, and hundreds of toxic chemicals.",
  "Air purifiers with smart sensors automatically adjust fan speed based on air quality.",
  "Pollen can stick to clothing and pets, bringing outdoor allergens inside.",
  "Air quality is worse on the leeward side of industrial areas due to wind patterns.",
  "Pollen counts are lower after rain because water washes pollen from the air.",
  "Air pollution exposure is linked to increased anxiety and depression rates.",
  "Pollen grains can be as small as 10 microns or as large as 100 microns.",
  "Air quality sensors in smartphones are becoming more accurate and affordable.",
  "Indoor air quality is worse in energy-efficient homes without proper ventilation.",
  "Pollen counts are highest on warm, dry, windy days.",
  "Pollen grains can remain viable for weeks in the right conditions.",
  "Indoor air quality is affected by outdoor pollution, especially in urban areas.",
  "Pollen can cause cross-reactivity with certain foods, triggering oral allergy syndrome.",
  "Pollen counts are lower in the evening as pollen settles to the ground.",
  "Indoor air quality is worse in basements due to radon and moisture issues.",
  "Pollen can be carried indoors on shoes, clothing, and pets.",
  "Air pollution from wildfires can affect air quality thousands of miles away.",
  "Pollen counts are lower in urban areas due to less vegetation.",
  "Indoor air quality is worse in older homes due to lead paint and asbestos.",
  "Pollen can remain airborne for hours on windy days.",
  "Pollen counts are higher in suburban areas with more trees and grass.",
  "Indoor air quality is worse in homes with attached garages due to vehicle emissions.",
  "Pollen can trigger asthma attacks even at low concentrations in sensitive individuals.",
  "Air quality improves when you use exhaust fans in bathrooms and kitchens.",
  "Air pollution from pets contributes to indoor allergen levels, especially dander.",
  "Pollen counts are lower at higher elevations due to fewer plants.",
  "Air quality improves when you maintain indoor humidity between 30-50%.",
  "Indoor air quality is worse in homes with wall-to-wall carpeting.",
  "Air pollution from printers and copiers can release ultrafine particles and VOCs.",
  "Pollen can cause eye irritation, runny nose, and sneezing in allergic individuals.",
  "Air quality improves when you use natural cleaning products instead of chemical ones.",
  "Air pollution from candles and incense contributes to indoor PM2.5 levels.",
  "Pollen counts are lower in coastal areas due to sea breezes.",
  "Air quality improves when you avoid using aerosol sprays indoors.",
  "Indoor air quality is worse in homes with poor insulation and air leaks.",
  "Air pollution from fireplaces and wood stoves contributes significantly to winter PM2.5.",
  "Pollen can remain on surfaces for days without proper cleaning.",
  "Air quality improves when you use door mats to trap outdoor pollutants.",
  "Air pollution from hobbies like painting or woodworking can affect indoor air quality.",
  "Pollen counts are higher in rural areas with more agricultural land.",
  "Air quality improves when you regularly clean and maintain HVAC systems.",
  "Indoor air quality is worse in homes with moisture problems and water damage.",
  "Air pollution from personal care products contributes to indoor VOC levels.",
  "Pollen can be reduced indoors by using HEPA filters in HVAC systems.",
  "Air quality improves when you avoid storing chemicals and gasoline indoors.",
  "Air pollution from dry cleaning chemicals can off-gas in closets for days.",
  "Pollen counts are lower in winter when most plants are dormant.",
  "Air quality improves when you use low-emission building materials and furnishings.",
  "Indoor air quality is worse in homes with attached garages where cars idle.",
  "Air pollution from new carpets can release VOCs for months after installation.",
  "Pollen can be tracked indoors on shoes and should be removed at the door.",
  "Air quality improves when you avoid using pesticides and herbicides indoors.",
  "Air pollution from air fresheners contributes significantly to indoor VOC levels.",
  "Pollen counts are higher in the morning and lower in the evening.",
  "Air quality improves when you use natural fiber furnishings instead of synthetic ones.",
  "Indoor air quality is worse in homes with smoking residents or visitors.",
  "Air pollution from mothballs and other pest control products can affect indoor air.",
  "Pollen can be reduced by showering and changing clothes after being outdoors.",
  "Air quality improves when you use low-VOC adhesives and sealants.",
  "Air pollution from scented products contributes to indoor air quality problems.",
  "Pollen counts are affected by temperature, with warmer weather increasing pollen production.",
  "Air quality improves when you avoid idling vehicles in attached garages.",
  "Indoor air quality is worse in homes with poor ventilation and air circulation.",
  "Air pollution from craft supplies and art materials can release harmful chemicals.",
  "Pollen can be filtered from indoor air using high-efficiency air filters.",
  "Air quality improves when you use mechanical ventilation to bring in fresh outdoor air.",
  "Air pollution from building materials like particleboard releases formaldehyde over time.",
  "Pollen counts are lower on rainy days as rain washes pollen from the air.",
  "Air quality improves when you eliminate sources of combustion like gas stoves.",
  "Indoor air quality is worse in homes with inadequate outdoor air exchange rates.",
  "Air pollution from household dust contains allergens, chemicals, and heavy metals.",
  "Pollen can cause respiratory symptoms to worsen in people with asthma.",
  "Air quality improves when you use natural ventilation strategies like cross-ventilation.",
  "Air pollution from vehicle exhaust can enter homes through attached garages.",
  "Pollen counts are higher in areas with more flowering plants and trees.",
  "Air quality improves when you use air purifiers with both HEPA and carbon filters.",
  "Indoor air quality is worse in homes with inadequate moisture control.",
  "Air pollution from secondhand smoke affects indoor air quality for hours after smoking.",
  "Pollen can be reduced indoors by keeping windows closed during high pollen days.",
  "Air quality improves when you avoid using products with strong fragrances indoors.",
  "Air pollution from outdoor sources can infiltrate homes through cracks and openings.",
  "Pollen counts are affected by wind, with higher winds spreading pollen further.",
  "Air quality improves when you use source control to eliminate pollutants at the source.",
  "Indoor air quality is worse in homes near busy roads or industrial facilities.",
  "Air pollution from lawn care equipment can affect outdoor and indoor air quality.",
  "Air quality improves when you maintain clean air filters in heating and cooling systems.",
  "Air pollution from construction and renovation activities can significantly impact indoor air.",
  "Pollen counts are lower in areas with less vegetation and more concrete surfaces.",
  "Air quality improves when you use integrated pest management instead of chemical pesticides.",
  "Indoor air quality is worse in homes with inadequate exhaust ventilation in bathrooms and kitchens.",
  "Pollen can remain suspended in indoor air for hours without proper filtration.",
  "Air quality improves when you use low-emission paints, stains, and finishes.",
  "Air pollution from outdoor grills and barbecues can affect nearby indoor air quality.",
  "Pollen counts are higher during the day and lower at night.",
  "Air quality improves when you avoid storing volatile chemicals like gasoline indoors.",
  "Indoor air quality is worse in homes with inadequate fresh air ventilation rates.",
  "Air pollution from traffic is highest during morning and evening rush hours.",
  "Pollen can be brought indoors on pets and should be wiped off regularly.",
  "Air quality improves when you use natural materials like wood, cotton, and wool.",
  "Air pollution from industrial facilities can affect air quality for miles downwind.",
  "Pollen counts are affected by humidity, with lower humidity increasing pollen dispersal.",
  "Air quality improves when you eliminate unnecessary idling of vehicles near your home.",
  "Indoor air quality is worse in homes with poor maintenance of HVAC systems.",
  "Air pollution from wildfires can persist in the atmosphere for weeks.",
  "Pollen can cause symptoms to worsen when combined with air pollution exposure.",
  "Air quality improves when you use demand-controlled ventilation based on occupancy.",
  "Air pollution from agricultural activities contributes to rural air quality problems.",
  "Pollen counts are higher in spring and fall during peak blooming seasons.",
  "Air quality improves when you use air-sealing techniques to prevent outdoor pollutants from entering.",
  "Indoor air quality is worse in homes with inadequate control of moisture and humidity.",
  "Pollen can be reduced by using air conditioning instead of opening windows.",
  "Air quality improves when you choose low-emission appliances and equipment.",
  "Air pollution from shipping and maritime activities contributes to coastal air quality issues.",
  "Pollen counts are lower in urban areas due to the heat island effect and less vegetation.",
  "Air quality improves when you use green cleaning practices and products.",
  "Indoor air quality is worse in homes with inadequate ventilation during and after renovation.",
  "Air pollution from mining and extraction activities can affect regional air quality.",
  "Pollen can trigger asthma exacerbations even in well-controlled asthma patients.",
  "Air quality improves when you use energy recovery ventilation to maintain indoor air quality.",
  "Air pollution from waste management facilities can affect nearby communities.",
  "Pollen counts are affected by climate change, with longer and more intense pollen seasons.",
  "Air quality improves when you avoid using products that release harmful chemicals indoors.",
];

const EducationalMicroTips: React.FC = () => {
  const [currentTip, setCurrentTip] = useState('');
  const [tipIndex, setTipIndex] = useState(0);

  useEffect(() => {
    // Start with first tip
    setCurrentTip(microTips[0]);
  }, []);

  const showNextTip = () => {
    const nextIndex = (tipIndex + 1) % microTips.length;
    setTipIndex(nextIndex);
    setCurrentTip(microTips[nextIndex]);
  };

  const showPreviousTip = () => {
    const prevIndex = (tipIndex - 1 + microTips.length) % microTips.length;
    setTipIndex(prevIndex);
    setCurrentTip(microTips[prevIndex]);
  };

  return (
    <div className="card bg-gradient-to-br from-blue-50 to-purple-50">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center">
          <LightBulbIcon className="w-5 h-5 text-yellow-500 mr-2" />
          <h3 className="text-sm font-semibold text-gray-900">Did You Know?</h3>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={showPreviousTip}
            className="text-xs text-blue-600 hover:text-blue-700 flex items-center p-1 hover:bg-blue-100 rounded"
            aria-label="Previous tip"
          >
            <ArrowLeftIcon className="w-4 h-4" />
          </button>
          <button
            onClick={showNextTip}
            className="text-xs text-blue-600 hover:text-blue-700 flex items-center p-1 hover:bg-blue-100 rounded"
            aria-label="Next tip"
          >
            <ArrowRightIcon className="w-4 h-4" />
          </button>
        </div>
      </div>
      
      <p className="text-sm text-gray-700 leading-relaxed">
        {currentTip}
      </p>
    </div>
  );
};

export default EducationalMicroTips;
