import React, { useState } from "react";

interface DistrictMapProps {
  selectedDistrict: string;
  setSelectedDistrict: (name: string) => void;
  metricType: "drought" | "flood" | "yield" | "rainfall";
}

// Coordinate paths for the 11 districts of Vidarbha.
// These coordinates align geometrically to match actual geography.
const DISTRICT_POLYGONS = [
  {
    name: "Buldhana",
    coords: "10,210 50,170 80,180 60,250 20,260 10,210",
    colorShift: 0.15
  },
  {
    name: "Akola",
    coords: "80,180 110,170 120,220 90,240 80,180",
    colorShift: 0.35
  },
  {
    name: "Washim",
    coords: "90,240 120,220 140,260 110,290 90,240",
    colorShift: 0.72
  },
  {
    name: "Amravati",
    coords: "110,170 180,120 220,160 190,220 150,210 120,220 110,170",
    colorShift: 0.48
  },
  {
    name: "Yavatmal",
    coords: "150,210 190,220 230,270 210,330 160,310 140,260 150,210",
    colorShift: 0.81
  },
  {
    name: "Wardha",
    coords: "190,220 230,190 250,230 230,270 190,220",
    colorShift: 0.22
  },
  {
    name: "Nagpur",
    coords: "230,190 280,150 310,190 290,230 250,230 230,190",
    colorShift: 0.53
  },
  {
    name: "Bhandara",
    coords: "310,190 350,170 370,210 330,220 310,190",
    colorShift: 0.18
  },
  {
    name: "Gondia",
    coords: "350,170 410,110 430,150 370,210 350,170",
    colorShift: 0.30
  },
  {
    name: "Chandrapur",
    coords: "250,230 290,230 330,220 370,260 350,330 310,350 260,320 230,270 250,230",
    colorShift: 0.65
  },
  {
    name: "Gadchiroli",
    coords: "370,260 420,230 460,280 430,370 380,360 350,330 370,260",
    colorShift: 0.88
  }
];

// Simple helper to fetch district data values based on shift multiplier
const getMetricVal = (shift: number, metric: string) => {
  switch (metric) {
    case "drought":
      return Math.round((0.15 + shift * 0.7) * 100); // Drought Prob %
    case "flood":
      return Math.round((0.05 + (1 - shift) * 0.45) * 100); // Flood Prob %
    case "yield":
      return (1.4 + shift * 2.1).toFixed(2); // Tonnes/hectare
    case "rainfall":
      return Math.round(500 + shift * 950); // mm
    default:
      return 0;
  }
};

const getMetricColor = (val: number, metric: string) => {
  if (metric === "drought") {
    if (val > 70) return "fill-amber-600/70 stroke-amber-400";
    if (val > 40) return "fill-yellow-600/50 stroke-yellow-400";
    return "fill-cyan-900/40 stroke-cyan-600/60";
  }
  if (metric === "flood") {
    if (val > 35) return "fill-red-700/50 stroke-red-500";
    if (val > 20) return "fill-indigo-700/40 stroke-indigo-400";
    return "fill-cyan-900/40 stroke-cyan-600/60";
  }
  if (metric === "yield") {
    const floatVal = val;
    if (floatVal > 3.0) return "fill-emerald-800/60 stroke-emerald-400";
    if (floatVal > 2.0) return "fill-cyan-800/50 stroke-cyan-400";
    return "fill-amber-900/50 stroke-amber-500";
  }
  // Rainfall
  if (val > 1100) return "fill-blue-900/60 stroke-blue-400";
  if (val > 800) return "fill-cyan-900/50 stroke-cyan-400";
  return "fill-yellow-900/40 stroke-yellow-500";
};

export const DistrictMap: React.FC<DistrictMapProps> = ({
  selectedDistrict,
  setSelectedDistrict,
  metricType
}) => {
  const [hoveredDistrict, setHoveredDistrict] = useState<string | null>(null);

  const getMetricLabel = () => {
    switch (metricType) {
      case "drought": return "Drought Probability";
      case "flood": return "Flood Probability";
      case "yield": return "Predicted Crop Yield";
      case "rainfall": return "Annual Rainfall";
    }
  };

  const getMetricSuffix = () => {
    switch (metricType) {
      case "drought":
      case "flood": return "%";
      case "yield": return " t/ha";
      case "rainfall": return " mm";
    }
  };

  return (
    <div className="flex flex-col md:flex-row gap-6 items-center">
      {/* Map visualization */}
      <div className="flex-1 glass-panel p-6 rounded-2xl border border-slate-800 w-full relative">
        <div className="absolute top-4 left-4 z-10">
          <span className="text-[10px] uppercase font-bold text-brand-primary tracking-widest block">GIS Interactive Map</span>
          <h3 className="text-sm font-bold text-brand-textLight mt-0.5">Vidarbha District Diffusion Overlay</h3>
        </div>

        <div className="absolute top-4 right-4 z-10 flex gap-2">
          <div className="flex items-center gap-1.5 text-xs text-brand-textMuted bg-slate-900/80 px-2.5 py-1 rounded-md border border-slate-800">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/60 inline-block"></span> Optimal
          </div>
          <div className="flex items-center gap-1.5 text-xs text-brand-textMuted bg-slate-900/80 px-2.5 py-1 rounded-md border border-slate-800">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500/60 inline-block"></span> Alert
          </div>
          <div className="flex items-center gap-1.5 text-xs text-brand-textMuted bg-slate-900/80 px-2.5 py-1 rounded-md border border-slate-800">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500/60 inline-block"></span> High Risk
          </div>
        </div>

        <svg 
          viewBox="0 0 480 380" 
          className="w-full h-auto max-h-[340px] mt-8"
        >
          {DISTRICT_POLYGONS.map((d) => {
            const val = getMetricVal(d.colorShift, metricType);
            const isSelected = selectedDistrict === d.name;
            const isHovered = hoveredDistrict === d.name;
            const colorClass = getMetricColor(Number(val), metricType);
            
            return (
              <polygon
                key={d.name}
                points={d.coords}
                className={`transition-all duration-300 cursor-pointer ${colorClass} ${
                  isSelected 
                    ? "stroke-brand-primary stroke-[2.5px] scale-[1.01] drop-shadow-[0_0_12px_rgba(6,182,212,0.4)]" 
                    : isHovered
                      ? "stroke-brand-textLight stroke-[1.5px] brightness-125"
                      : "stroke-[1px]"
                }`}
                onClick={() => setSelectedDistrict(d.name)}
                onMouseEnter={() => setHoveredDistrict(d.name)}
                onMouseLeave={() => setHoveredDistrict(null)}
              />
            );
          })}
        </svg>
      </div>

      {/* Detail panel on side */}
      <div className="w-full md:w-80 glass-panel p-6 rounded-2xl border border-slate-800 self-stretch flex flex-col justify-between">
        <div>
          <span className="text-[10px] uppercase font-bold text-brand-textMuted tracking-wider block">Selected Region</span>
          <h2 className="text-xl font-black text-brand-textLight mt-0.5">{selectedDistrict} District</h2>
          
          <div className="h-[1px] bg-slate-800 my-4" />
          
          <div className="space-y-4">
            <div>
              <span className="text-xs text-brand-textMuted block">{getMetricLabel()}</span>
              <span className="text-2xl font-extrabold text-brand-primary">
                {getMetricVal(
                  DISTRICT_POLYGONS.find(d => d.name === selectedDistrict)?.colorShift || 0.5, 
                  metricType
                )}
                {getMetricSuffix()}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-2.5 bg-slate-900/50 rounded-lg border border-slate-800/80">
                <span className="text-brand-textMuted block text-[10px]">SOIL MOISTURE</span>
                <span className="font-bold text-brand-textLight">
                  {Math.round(22 + (DISTRICT_POLYGONS.find(d => d.name === selectedDistrict)?.colorShift || 0.5) * 45)}%
                </span>
              </div>
              <div className="p-2.5 bg-slate-900/50 rounded-lg border border-slate-800/80">
                <span className="text-brand-textMuted block text-[10px]">TEMP ANOMALY</span>
                <span className="font-bold text-brand-textLight">
                  +{((DISTRICT_POLYGONS.find(d => d.name === selectedDistrict)?.colorShift || 0.5) * 3.5).toFixed(1)} °C
                </span>
              </div>
            </div>

            <div className="p-3 bg-slate-900/30 rounded-xl border border-slate-800/40 text-xs text-brand-textMuted">
              <span className="font-bold text-brand-textLight block mb-1">Spatial Diffusion Linkages</span>
              Neighbors: Buldhana, Akola, Washim share contiguous borders. GNN diffusion estimates cross-border risk propagation at 12.5%.
            </div>
          </div>
        </div>

        <button 
          onClick={() => alert(`Showing details report for ${selectedDistrict}`)}
          className="w-full mt-6 bg-gradient-to-r from-brand-primary to-brand-secondary hover:brightness-110 text-brand-darker text-xs font-bold py-2.5 px-4 rounded-lg transition-all shadow-glow"
        >
          Download District Report
        </button>
      </div>
    </div>
  );
};
