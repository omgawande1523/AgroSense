import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, 
  BarChart, Bar, LineChart, Line, Legend, CartesianGrid, Cell,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar
} from "recharts";
import { 
  AlertTriangle, CheckCircle, TrendingUp, HelpCircle, 
  Play, RefreshCw, Send, ShieldCheck, Sun, Thermometer, Droplet, Wind,
  Eye, Calendar, ArrowRight, Layers, Award, Sparkles, Pause, Sliders
} from "lucide-react";
import { DistrictMap } from "../components/DistrictMap";

interface DashboardsProps {
  activeTab: string;
  selectedDistrict: string;
  setSelectedDistrict: (name: string) => void;
  userRole: string;
}

// ----------------------------------------------------
// Mock & Benchmark Data Arrays
// ----------------------------------------------------
const RAINFALL_FORECAST_DATA = [
  { day: "Day 1", predicted: 12.5, lower: 8.0, upper: 16.0 },
  { day: "Day 2", predicted: 18.2, lower: 12.5, upper: 24.0 },
  { day: "Day 3", predicted: 5.0, lower: 1.2, upper: 9.5 },
  { day: "Day 4", predicted: 0.0, lower: 0.0, upper: 1.0 },
  { day: "Day 5", predicted: 15.6, lower: 10.0, upper: 22.0 },
  { day: "Day 6", predicted: 24.1, lower: 18.0, upper: 32.0 },
  { day: "Day 7", predicted: 8.4, lower: 4.2, upper: 13.5 }
];

const HISTORICAL_DECADAL_DATA = [
  { decade: "1980-1990", rainfall: 840, temp: 33.2, anomaly: -0.45, ndvi: 0.58 },
  { decade: "1990-2000", rainfall: 890, temp: 33.5, anomaly: -0.15, ndvi: 0.60 },
  { decade: "2000-2010", rainfall: 810, temp: 34.1, anomaly: +0.22, ndvi: 0.55 },
  { decade: "2010-2020", rainfall: 865, temp: 34.4, anomaly: +0.55, ndvi: 0.62 },
  { decade: "2020-2024", rainfall: 830, temp: 34.8, anomaly: +0.92, ndvi: 0.64 }
];

const GLOBAL_IMPORTANCE_DATA = [
  { name: "Drought Index (SPI-30)", value: 32.0 },
  { name: "Vegetation Health (NDVI)", value: 28.0 },
  { name: "Water Retention (NDWI)", value: 18.0 },
  { name: "Temperature Anomaly", value: 12.0 },
  { name: "Soil Moisture (7-day)", value: 6.0 },
  { name: "Cumulative Precip (30-day)", value: 4.0 }
];

const ENSEMBLE_BENCHMARKS = [
  { name: "Random Forest", rmse: 0.35, mae: 0.25, mape: 10.4, r2: 0.74 },
  { name: "LightGBM", rmse: 0.30, mae: 0.22, mape: 9.1, r2: 0.80 },
  { name: "CatBoost", rmse: 0.29, mae: 0.21, mape: 8.7, r2: 0.81 },
  { name: "XGBoost", rmse: 0.28, mae: 0.20, mape: 8.5, r2: 0.82 },
  { name: "PyTorch LSTM", rmse: 0.34, mae: 0.26, mape: 10.5, r2: 0.76 },
  { name: "PyTorch Transformer", rmse: 0.32, mae: 0.24, mape: 9.8, r2: 0.78 },
  { name: "Model Ensemble (GNN)", rmse: 0.25, mae: 0.17, mape: 7.2, r2: 0.86 }
];

const CROP_COMPARE_DATA = [
  { crop: "Cotton", actual: 2.1, predicted: 2.3, loss: 8.5 },
  { crop: "Soybean", actual: 1.8, predicted: 1.9, loss: 5.2 },
  { crop: "Rice", actual: 3.2, predicted: 3.0, loss: -6.2 },
  { crop: "Pigeonpea", actual: 1.1, predicted: 1.25, loss: 12.0 },
  { crop: "Chickpea", actual: 1.4, predicted: 1.35, loss: -3.5 },
  { crop: "Wheat", actual: 2.6, predicted: 2.8, loss: 7.1 }
];

const CROP_RECOMMENDATIONS_POOL = {
  "Kharif": [
    { name: "Cotton", score: 92.5, yieldRange: "2.1 - 2.5 t/ha", confidence: 0.91, limiting: "None (Optimal)", window: "Mid June - Mid July" },
    { name: "Soybean", score: 85.0, yieldRange: "1.7 - 2.0 t/ha", confidence: 0.88, limiting: "Elevated temp stress", window: "Late June - Early July" },
    { name: "Rice", score: 55.4, yieldRange: "2.6 - 3.1 t/ha", confidence: 0.62, limiting: "Water shortage precipitation deficit", window: "June" },
    { name: "Pigeonpea", score: 88.2, yieldRange: "1.0 - 1.2 t/ha", confidence: 0.85, limiting: "None (Optimal)", window: "Early June - Late June" }
  ],
  "Rabi": [
    { name: "Chickpea", score: 95.0, yieldRange: "1.3 - 1.6 t/ha", confidence: 0.94, limiting: "None (Optimal)", window: "October - November" },
    { name: "Wheat", score: 82.1, yieldRange: "2.4 - 2.7 t/ha", confidence: 0.84, limiting: "Low Soil Moisture", window: "Late October - Mid November" }
  ]
};

const DISTRICTS_LIST = ["Nagpur", "Wardha", "Chandrapur", "Gadchiroli", "Bhandara", "Gondia", "Amravati", "Akola", "Washim", "Buldhana", "Yavatmal"];

export const Dashboards: React.FC<DashboardsProps> = ({ 
  activeTab, 
  selectedDistrict, 
  setSelectedDistrict,
  userRole
}) => {
  const [mapMetric, setMapMetric] = useState<"drought" | "flood" | "yield" | "rainfall">("drought");
  const [lang, setLang] = useState<"English" | "Hindi" | "Marathi">("English");
  
  // District Comparison Dashboard State
  const [compDistrictA, setCompDistrictA] = useState<string>("Nagpur");
  const [compDistrictB, setCompDistrictB] = useState<string>("Amravati");

  // Crop Recommendation Panel state
  const [recSeason, setRecSeason] = useState<"Kharif" | "Rabi">("Kharif");
  const [recTemp, setRecTemp] = useState<number>(28.5);
  const [recRain, setRecRain] = useState<number>(750.0);
  const [recMoisture, setRecMoisture] = useState<number>(42.0);

  // Satellite Viewer State
  const [satLayer, setSatLayer] = useState<"ndvi" | "ndwi" | "lst">("ndvi");
  const [temporalFrame, setTemporalFrame] = useState<number>(3); // 1 to 5 representing time
  const [isPlayingSatellite, setIsPlayingSatellite] = useState<boolean>(false);

  // Explainability sliders
  const [exYield, setExYield] = useState(2.45);
  const [exDrought, setExDrought] = useState(-1.8);
  const [exMoisture, setExMoisture] = useState(28);
  const [exTempAnom, setExTempAnom] = useState(3.2);

  // Retrain model trigger
  const [isRetraining, setIsRetraining] = useState(false);
  const [retrainSuccess, setRetrainSuccess] = useState(false);

  // Alert simulation states
  const [alertPhone, setAlertPhone] = useState("+91 98765 43210");
  const [alertType, setAlertType] = useState("Heavy Rainfall");
  const [isAlertSending, setIsAlertSending] = useState(false);
  const [alertSentLog, setAlertSentLog] = useState<string[]>([]);

  // Simulation: Animate satellite / rainfall frames
  useEffect(() => {
    let interval: any;
    if (isPlayingSatellite) {
      interval = setInterval(() => {
        setTemporalFrame(prev => (prev === 5 ? 1 : prev + 1));
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [isPlayingSatellite]);

  // SHAP waterfall calculator based on state variables
  const getWaterfallData = () => {
    const baseValue = 2.15;
    let cRain = exDrought < -1.0 ? -0.55 : 0.15;
    let cDsi = exDrought < -1.5 ? -0.70 : 0.20;
    let cSoil = exMoisture < 30.0 ? -0.40 : 0.25;
    let cTemp = -exTempAnom * 0.12;

    const currentCalculated = baseValue + cRain + cDsi + cSoil + cTemp;
    const diff = exYield - currentCalculated;
    cRain += diff; // Adjust first element to sum precisely to the slider's yield prediction

    return [
      { name: "Base Expected", value: baseValue, color: "#94a3b8" },
      { name: "Vegetation (NDVI)", value: Number(cRain.toFixed(2)), color: cRain > 0 ? "#10b981" : "#ef4444" },
      { name: "Water Index (NDWI)", value: Number(cDsi.toFixed(2)), color: cDsi > 0 ? "#10b981" : "#ef4444" },
      { name: "Drought Index (DSI)", value: Number(cSoil.toFixed(2)), color: cSoil > 0 ? "#10b981" : "#ef4444" },
      { name: "Temperature Stress", value: Number(cTemp.toFixed(2)), color: cTemp > 0 ? "#10b981" : "#ef4444" },
      { name: "Final Prediction", value: exYield, color: "#06b6d4" }
    ];
  };

  const waterfallData = getWaterfallData();

  // Multi-lingual Early Warnings mapping
  const warningTranslations = {
    "Heavy Rainfall": {
      English: `EMERGENCY: Heavy rainfall expected in ${selectedDistrict} over the next 24 hours. Seek safe shelter and avoid low-lying regions.`,
      Hindi: `आपातकालीन: अगले 24 घंटों में ${selectedDistrict} में भारी बारिश की संभावना है। सुरक्षित स्थानों पर जाएं और निचले क्षेत्रों से बचें।`,
      Marathi: `आणीबाणी: पुढील २४ तासांत ${selectedDistrict} मध्ये मुसळधार पावसाची शक्यता आहे. सुरक्षित ठिकाणी आश्रय घ्या आणि सखल भागात जाणे टाळा।`
    },
    "Drought Warning": {
      English: `ADVISORY: Severe drought conditions detected in ${selectedDistrict}. Optimize crop irrigation schedules and consult crop advisory guides.`,
      Hindi: `सलाह: ${selectedDistrict} में गंभीर सूखे की स्थिति देखी गई है। फसल सिंचाई कार्यक्रम में सुधार करें और सलाहकार गाइड से परामर्श लें।`,
      Marathi: `सल्ला: ${selectedDistrict} मध्ये तीव्र दुष्काळ सदृश परिस्थिती आढळली आहे. पिकांच्या सिंचन वेळेचे योग्य नियोजन करा आणि सल्लागाराचा सल्ला घ्या।`
    },
    "Flood Warning": {
      English: `CRITICAL: High flood risk in ${selectedDistrict}. Evacuate low-lying areas. Move livestock to elevated elevations immediately.`,
      Hindi: `महत्वपूर्ण: ${selectedDistrict} में बाढ़ का उच्च खतरा। निचले इलाकों को खाली करें। पशुओं को तुरंत ऊंचाई पर ले जाएं।`,
      Marathi: `अतिशय महत्त्वाचे: ${selectedDistrict} मध्ये पूर येण्याचा धोका जास्त आहे. सखल भाग रिकामा करा. पाळीव प्राण्यांना त्वरित उंचावर हलवा।`
    },
    "Crop Disease Climate conditions": {
      English: `ALERT: Elevated humidity and temp in ${selectedDistrict} increase risk of crop fungal diseases. Inspect cotton/soybean crops.`,
      Hindi: `चेतावनी: ${selectedDistrict} में बढ़ी हुई आर्द्रता और तापमान से फसलों में फंगल रोग का खतरा बढ़ गया है। कपास/सोयाबीन की जांच करें।`,
      Marathi: `इशारा: ${selectedDistrict} मधील वाढती आर्द्रता आणि तापमान यामुळे पिकांवर बुरशीजन्य रोगांचा प्रादुर्भाव वाढू शकतो. कापूस/सोयाबीन पिकांची पाहणी करा।`
    }
  };

  const activeWarningText = warningTranslations[alertType as keyof typeof warningTranslations]?.[lang] || "";

  // Retrain ML pipeline trigger simulation
  const handleRetrain = () => {
    setIsRetraining(true);
    setRetrainSuccess(false);
    setTimeout(() => {
      setIsRetraining(false);
      setRetrainSuccess(true);
      setTimeout(() => setRetrainSuccess(false), 5000);
    }, 3000);
  };

  // SMS dispatch simulation
  const handleSendAlert = () => {
    setIsAlertSending(true);
    setTimeout(() => {
      setIsAlertSending(false);
      setAlertSentLog(prev => [
        `[${new Date().toLocaleTimeString()}] Sent alert to ${alertPhone} in ${lang}: "${activeWarningText.slice(0, 45)}..."`,
        ...prev
      ]);
    }, 1200);
  };

  // Generate simulated 2D Satellite Raster Grid Cells for the visualizer
  const getRasterCells = () => {
    const cells = [];
    // 8x8 Grid for Visualizer
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        // Base values perturbed by coordinates and selected time frame
        const noise = Math.sin(r * 0.5 + c * 0.4) * 0.15;
        const timeOffset = (temporalFrame - 3) * 0.08;
        
        let val = 0.5 + noise + timeOffset;
        let color = "bg-emerald-900/40 border-emerald-500/25";
        
        if (satLayer === "ndvi") {
          val = Math.max(0.1, Math.min(0.85, val + 0.1));
          if (val > 0.6) color = "bg-emerald-700/60 border-emerald-400/40";
          else if (val > 0.4) color = "bg-yellow-600/40 border-yellow-400/30";
          else color = "bg-red-800/40 border-red-500/30";
        } else if (satLayer === "ndwi") {
          val = Math.max(-0.2, Math.min(0.7, val - 0.1));
          if (val > 0.4) color = "bg-blue-800/60 border-blue-400/40";
          else if (val > 0.1) color = "bg-cyan-800/40 border-cyan-500/30";
          else color = "bg-yellow-800/40 border-yellow-500/30";
        } else { // LST
          val = Math.max(22.0, Math.min(48.0, 28.0 + val * 20.0));
          if (val > 40) color = "bg-red-800/70 border-red-500";
          else if (val > 30) color = "bg-orange-700/50 border-orange-400/40";
          else color = "bg-cyan-800/40 border-cyan-500/30";
        }
        
        cells.push({ row: r, col: c, value: val, color });
      }
    }
    return cells;
  };

  const rasterCells = getRasterCells();

  // Radar chart stats for District Comparison
  const getRadarCompareData = () => {
    const isKharif = recSeason === "Kharif";
    return [
      { subject: "Drought SPI-30", Nagpur: 32, Amravati: 72, Wardha: 45, Chandrapur: 65, Buldhana: 82, Yavatmal: 68 },
      { subject: "Flood Risk Index", Nagpur: 12, Amravati: 5, Wardha: 8, Chandrapur: 18, Buldhana: 3, Yavatmal: 10 },
      { subject: "Soil Moisture (%)", Nagpur: 48, Amravati: 26, Wardha: 38, Chandrapur: 40, Buldhana: 20, Yavatmal: 31 },
      { subject: "NDVI Vegetation", Nagpur: 68, Amravati: 45, Wardha: 60, Chandrapur: 62, Buldhana: 38, Yavatmal: 52 },
      { subject: "Crop Suitability", Nagpur: 85, Amravati: 52, Wardha: 78, Chandrapur: 70, Buldhana: 42, Yavatmal: 62 }
    ];
  };

  const radarCompareData = getRadarCompareData();

  return (
    <div className="flex-grow min-h-screen p-8 bg-brand-darker">
      <AnimatePresence mode="wait">
        
        {/* EXECUTIVE OVERVIEW & MAPS */}
        {activeTab === "executive" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div className="flex justify-between items-center border-b border-slate-800 pb-4">
              <div>
                <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">AgroSense Climate Intelligence</span>
                <h2 className="text-3xl font-black text-brand-textLight">Regional Climate Dashboard</h2>
              </div>
              
              <div className="flex gap-1.5 bg-brand-dark p-1 rounded-lg border border-slate-800">
                {(["drought", "flood", "yield", "rainfall"] as const).map((m) => (
                  <button
                    key={m}
                    onClick={() => setMapMetric(m)}
                    className={`px-3 py-1.5 rounded-md text-[10px] uppercase font-bold tracking-wider transition-all ${
                      mapMetric === m 
                        ? "bg-brand-primary text-brand-darker shadow-glow" 
                        : "text-brand-textMuted hover:text-brand-textLight"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>

            {/* GIS Map & Side stats */}
            <DistrictMap 
              selectedDistrict={selectedDistrict} 
              setSelectedDistrict={setSelectedDistrict} 
              metricType={mapMetric} 
            />

            {/* Quick Metrics Grid */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="glass-panel p-5 rounded-2xl border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold text-brand-textMuted uppercase tracking-wider block">Climate Risk State</span>
                  <span className="text-lg font-black text-amber-500 mt-1 block">SPI-30 Drought Warning</span>
                </div>
                <div className="w-10 h-10 rounded-full bg-amber-500/10 flex items-center justify-center border border-amber-500/30">
                  <AlertTriangle className="w-5 h-5 text-amber-500" />
                </div>
              </div>

              <div className="glass-panel p-5 rounded-2xl border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold text-brand-textMuted uppercase tracking-wider block">GNN Spatial Linkage</span>
                  <span className="text-lg font-black text-brand-primary mt-1 block">GAT Attention Active</span>
                </div>
                <div className="w-10 h-10 rounded-full bg-cyan-500/10 flex items-center justify-center border border-brand-primary/30">
                  <TrendingUp className="w-5 h-5 text-brand-primary" />
                </div>
              </div>

              <div className="glass-panel p-5 rounded-2xl border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold text-brand-textMuted uppercase tracking-wider block">Early Warnings</span>
                  <span className="text-lg font-black text-brand-secondary mt-1 block">Twilio SMS Online</span>
                </div>
                <div className="w-10 h-10 rounded-full bg-emerald-500/10 flex items-center justify-center border border-brand-secondary/30">
                  <CheckCircle className="w-5 h-5 text-brand-secondary" />
                </div>
              </div>

              <div className="glass-panel p-5 rounded-2xl border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold text-brand-textMuted uppercase tracking-wider block">Explainable SHAP Model</span>
                  <span className="text-lg font-black text-brand-textLight mt-1 block">94.8% Auditable</span>
                </div>
                <div className="w-10 h-10 rounded-full bg-pink-500/10 flex items-center justify-center border border-brand-accent/30">
                  <HelpCircle className="w-5 h-5 text-pink-500" />
                </div>
              </div>
            </div>

            {/* Satellite Imagery grid player */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Satellite Viewer Card */}
              <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-center mb-6">
                    <div>
                      <span className="text-[10px] uppercase font-bold text-brand-primary tracking-widest block">Remote Sensing Viewer</span>
                      <h3 className="text-sm font-bold text-brand-textLight mt-0.5">Sentinel-2 Raster Indexes ({selectedDistrict})</h3>
                    </div>
                    
                    <div className="flex gap-1.5 bg-slate-900 px-2 py-1 rounded-md border border-slate-800 text-xs">
                      {(["ndvi", "ndwi", "lst"] as const).map((layer) => (
                        <button
                          key={layer}
                          onClick={() => setSatLayer(layer)}
                          className={`px-2.5 py-1 rounded capitalize font-semibold transition-all ${
                            satLayer === layer 
                              ? "bg-slate-800 text-brand-primary border border-slate-700" 
                              : "text-brand-textMuted hover:text-brand-textLight"
                          }`}
                        >
                          {layer.toUpperCase()}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* 2D Raster Grid Layout */}
                  <div className="grid grid-cols-8 gap-1.5 max-w-[420px] mx-auto bg-slate-950 p-3 rounded-xl border border-slate-800/80">
                    {rasterCells.map((cell, idx) => (
                      <div
                        key={idx}
                        className={`aspect-square w-full rounded border flex items-center justify-center text-[8px] font-bold ${cell.color} transition-all duration-500 hover:scale-105`}
                        title={`Cell val: ${cell.value.toFixed(2)}`}
                      >
                        {satLayer === "lst" ? `${Math.round(cell.value)}` : cell.value.toFixed(1)}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Animated Replay Controls */}
                <div className="mt-6 pt-4 border-t border-slate-800 flex flex-col sm:flex-row items-center gap-4">
                  <button
                    onClick={() => setIsPlayingSatellite(!isPlayingSatellite)}
                    className="flex items-center gap-2 bg-slate-900 border border-slate-800 hover:border-brand-primary hover:text-brand-primary text-xs font-bold py-2 px-4 rounded-lg transition-all"
                  >
                    {isPlayingSatellite ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                    {isPlayingSatellite ? "Pause Playback" : "Animate Playback"}
                  </button>

                  <div className="flex-1 flex items-center gap-3 w-full">
                    <span className="text-[10px] font-mono text-brand-textMuted w-16">Frame {temporalFrame}/5</span>
                    <input 
                      type="range" min="1" max="5" step="1"
                      value={temporalFrame} onChange={(e) => setTemporalFrame(Number(e.target.value))}
                      className="flex-1 accent-cyan-500 bg-slate-800 rounded-lg appearance-none h-1.5"
                    />
                    <span className="text-[10px] text-brand-textMuted font-bold">Time Slider</span>
                  </div>
                </div>
              </div>

              {/* Climate Anomaly Explorer */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] uppercase font-bold text-brand-primary tracking-widest block">Decadal Climate Trends</span>
                  <h3 className="text-sm font-bold text-brand-textLight mt-0.5 mb-4">Historical Climate & Vegetation Anomalies</h3>
                  
                  <div className="h-60 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={HISTORICAL_DECADAL_DATA}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="decade" stroke="#94a3b8" />
                        <YAxis stroke="#94a3b8" />
                        <Tooltip contentStyle={{ backgroundColor: "#0a0f1d", borderColor: "#1e293b" }} />
                        <Area type="monotone" dataKey="ndvi" name="Canopy NDVI" stroke="#10b981" fill="#10b981" fillOpacity={0.15} />
                        <Area type="monotone" dataKey="anomaly" name="Temp Anomaly" stroke="#ef4444" fill="#ef4444" fillOpacity={0.15} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800 text-[10px] text-brand-textMuted leading-relaxed mt-4">
                  <span className="font-bold text-brand-textLight block mb-0.5">ENSO Anomalies Correlation</span>
                  Historical decadal peaks correlate with warming ENSO ONI indicators (+1.3C in 2023), inducing a 14.5% decline in regional crop yields.
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* FORECAST CENTER (UNREGULATED FORECASTING WITH BAYESIAN BANDS) */}
        {activeTab === "forecast" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div className="flex justify-between items-center border-b border-slate-800 pb-4">
              <div>
                <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Predictive Deep Learning</span>
                <h2 className="text-3xl font-black text-brand-textLight">Temporal Forecast Center</h2>
              </div>
              <div className="flex gap-2">
                <span className="px-3 py-1.5 bg-slate-900 border border-slate-800 text-[10px] uppercase font-bold text-brand-primary rounded-lg">
                  LSTM & Transformer Ensemble
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Bayesian forecast bands */}
              <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800">
                <div className="flex justify-between items-center mb-6">
                  <div>
                    <h3 className="text-sm font-bold text-brand-textLight">7-Day Precipitation Forecast</h3>
                    <span className="text-[10px] text-brand-textMuted">Exposing Bayesian prediction bounds estimated via Monte Carlo Dropout passes.</span>
                  </div>
                  <span className="text-xs font-bold text-brand-primary bg-cyan-500/10 px-2.5 py-1 rounded-md border border-cyan-500/30">
                    Mean ± Uncertainty
                  </span>
                </div>

                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={RAINFALL_FORECAST_DATA}>
                      <defs>
                        <linearGradient id="bayesianBands" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.25}/>
                          <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.05}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="day" stroke="#94a3b8" />
                      <YAxis stroke="#94a3b8" />
                      <Tooltip contentStyle={{ backgroundColor: "#0a0f1d", borderColor: "#1e293b", color: "#f8fafc" }} />
                      <Legend />
                      <Area type="monotone" dataKey="upper" stroke="transparent" fill="url(#bayesianBands)" name="90th Percentile Confidence" />
                      <Area type="monotone" dataKey="lower" stroke="transparent" fill="#05070c" name="10th Percentile Confidence" />
                      <Line type="monotone" dataKey="predicted" stroke="#06b6d4" strokeWidth={2.5} name="Mean Prediction" activeDot={{ r: 8 }} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Multilingual advisory alerts */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="text-sm font-bold text-brand-textLight mb-4 flex items-center gap-2">
                    <CheckCircle className="w-4.5 h-4.5 text-brand-secondary" /> Multilingual Advisory Panels
                  </h3>
                  
                  <div className="flex gap-2 mb-4">
                    {(["English", "Hindi", "Marathi"] as const).map((l) => (
                      <button
                        key={l}
                        onClick={() => setLang(l)}
                        className={`flex-1 py-1.5 rounded-md text-[10px] font-bold border transition-all ${
                          lang === l 
                            ? "bg-brand-secondary text-brand-darker border-brand-secondary shadow-glow" 
                            : "text-brand-textMuted border-slate-800 hover:text-brand-textLight"
                        }`}
                      >
                        {l}
                      </button>
                    ))}
                  </div>

                  <div className="space-y-4 text-xs">
                    <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800">
                      <span className="font-bold text-brand-primary block mb-1">
                        {lang === "English" && "Cotton Cultivation Tip"}
                        {lang === "Hindi" && "कपास की खेती की सलाह"}
                        {lang === "Marathi" && "कापूस लागवड सल्ला"}
                      </span>
                      <p className="text-brand-textMuted leading-relaxed">
                        {lang === "English" && "Ensure field drainage is clear. Prepare sowing grids to prevent stagnant root moisture."}
                        {lang === "Hindi" && "सुनिश्चित करें कि खेत में जल निकासी की व्यवस्था है। स्थिर जड़ नमी से बचने के लिए बुवाई ग्रिड तैयार करें।"}
                        {lang === "Marathi" && "शेत जमिनीतील पाण्याचा निचरा व्यवस्थित असल्याची खात्री करा। मुळांमध्ये अतिरिक्त ओलावा साचू देऊ नका।"}
                      </p>
                    </div>

                    <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800">
                      <span className="font-bold text-brand-secondary block mb-1">
                        {lang === "English" && "Irrigation Advisory"}
                        {lang === "Hindi" && "सिंचाई सलाह"}
                        {lang === "Marathi" && "सिंचन सल्ला"}
                      </span>
                      <p className="text-brand-textMuted leading-relaxed">
                        {lang === "English" && "With 18.2mm rain predicted on Day 2, suspend artificial irrigation for next 48 hours."}
                        {lang === "Hindi" && "दूसरे दिन 18.2 मिमी बारिश के अनुमान के कारण, अगले 48 घंटों के लिए कृत्रिम सिंचाई को रोकें।"}
                        {lang === "Marathi" && "दुसऱ्या दिवशी १८.२ मिमी पावसाचा अंदाज असल्याने, पुढील ४८ तास कृत्रिम पाणी देणे बंद ठेवा।"}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-slate-800">
                  <span className="text-[10px] uppercase font-bold text-brand-textMuted tracking-wider block">Live Weather (NASA POWER Feed)</span>
                  <div className="grid grid-cols-4 gap-2 mt-2 text-center text-xs">
                    <div className="p-1.5 bg-slate-900/50 rounded-lg"><Thermometer className="w-4 h-4 mx-auto text-orange-400 mb-0.5" /> 33.4C</div>
                    <div className="p-1.5 bg-slate-900/50 rounded-lg"><Droplet className="w-4 h-4 mx-auto text-blue-400 mb-0.5" /> 71%</div>
                    <div className="p-1.5 bg-slate-900/50 rounded-lg"><Wind className="w-4 h-4 mx-auto text-cyan-400 mb-0.5" /> 3.8m/s</div>
                    <div className="p-1.5 bg-slate-900/50 rounded-lg"><Sun className="w-4 h-4 mx-auto text-yellow-400 mb-0.5" /> 16.5M</div>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* CROP RECOMMENDATION ENGINE TAB */}
        {activeTab === "crops" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div>
              <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Agricultural Decision Support</span>
              <h2 className="text-3xl font-black text-brand-textLight">Crop Recommendation Engine</h2>
              <p className="text-brand-textMuted text-xs mt-1">Multi-criteria suitability scoring predicting optimal crop varieties based on current anomalies.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Suitability Form Inputs */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-5 self-start">
                <div className="flex justify-between items-center border-b border-slate-800 pb-3">
                  <h3 className="text-xs uppercase font-bold text-brand-primary tracking-widest">Adjust Suitability Controls</h3>
                  <Sliders className="w-4 h-4 text-brand-primary" />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted block mb-1">Target Farming Season</label>
                  <div className="flex gap-2">
                    {(["Kharif", "Rabi"] as const).map((s) => (
                      <button
                        key={s}
                        onClick={() => setRecSeason(s)}
                        className={`flex-1 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                          recSeason === s 
                            ? "bg-brand-primary text-brand-darker border-brand-primary shadow-glow" 
                            : "text-brand-textMuted border-slate-800 hover:text-brand-textLight"
                        }`}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Average Temperature:</span>
                    <span className="font-bold text-brand-textLight">{recTemp}°C</span>
                  </label>
                  <input 
                    type="range" min="12" max="42" step="0.5"
                    value={recTemp} onChange={(e) => setRecTemp(Number(e.target.value))}
                    className="w-full accent-cyan-500 bg-slate-800 mt-1"
                  />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Expected Seasonal Rainfall:</span>
                    <span className="font-bold text-brand-textLight">{recRain} mm</span>
                  </label>
                  <input 
                    type="range" min="100" max="1800" step="50"
                    value={recRain} onChange={(e) => setRecRain(Number(e.target.value))}
                    className="w-full accent-cyan-500 bg-slate-800 mt-1"
                  />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Root Soil Moisture:</span>
                    <span className="font-bold text-brand-textLight">{recMoisture}%</span>
                  </label>
                  <input 
                    type="range" min="10" max="85" step="1"
                    value={recMoisture} onChange={(e) => setRecMoisture(Number(e.target.value))}
                    className="w-full accent-cyan-500 bg-slate-800 mt-1"
                  />
                </div>

                <div className="p-3 bg-slate-900/40 rounded-xl border border-slate-800 text-[10px] text-brand-textMuted leading-relaxed">
                  <span className="font-bold text-brand-textLight block mb-0.5 flex items-center gap-1">
                    <Sparkles className="w-3 h-3 text-yellow-400" /> Suitability Logic
                  </span>
                  MCDA algorithm weights Temperature (30%), Rainfall (40%), and Soil Moisture (30%) to output suitability rankings.
                </div>
              </div>

              {/* Suitable Crops Outputs */}
              <div className="lg:col-span-2 space-y-4">
                <h3 className="text-sm font-bold text-brand-textLight mb-2">Recommended Crops (Top Suitable)</h3>
                
                {CROP_RECOMMENDATIONS_POOL[recSeason].map((crop, idx) => {
                  // Compute dynamic adjustments based on sliders for interactive simulation
                  let tempDelta = Math.abs(recTemp - 26);
                  let rainDelta = recSeason === "Kharif" ? Math.max(0, 800 - recRain) : Math.max(0, 300 - recRain);
                  let suitMod = Math.max(20, Math.round(crop.score - tempDelta * 2 - rainDelta * 0.05));
                  
                  return (
                    <div 
                      key={crop.name} 
                      className="glass-panel p-5 rounded-2xl border border-slate-800 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 glass-card-glow"
                    >
                      <div className="flex items-center gap-4">
                        <div className="w-12 h-12 rounded-xl bg-cyan-500/10 border border-brand-primary/25 flex items-center justify-center">
                          <span className="font-black text-brand-primary text-sm">{idx + 1}</span>
                        </div>
                        <div>
                          <h4 className="font-black text-brand-textLight text-base">{crop.name}</h4>
                          <span className="text-[10px] text-brand-textMuted block">Sowing Window: {crop.window}</span>
                        </div>
                      </div>

                      {/* Suitability stats */}
                      <div className="grid grid-cols-3 gap-6 text-xs text-brand-textMuted">
                        <div>
                          <span className="text-[10px] block">SUITABILITY</span>
                          <span className="font-extrabold text-brand-primary text-sm">{suitMod}%</span>
                        </div>
                        <div>
                          <span className="text-[10px] block">EXPECTED YIELD</span>
                          <span className="font-bold text-brand-textLight text-xs">{crop.yieldRange}</span>
                        </div>
                        <div>
                          <span className="text-[10px] block">CONFIDENCE</span>
                          <span className="font-bold text-brand-secondary text-xs">{Math.round(crop.confidence * 100)}%</span>
                        </div>
                      </div>

                      {/* Limiting factors */}
                      <div className="text-right">
                        <span className="text-[10px] text-brand-textMuted block">LIMITING FACTOR</span>
                        <span className={`text-[10px] font-bold inline-block px-2.5 py-0.5 rounded border mt-0.5 ${
                          suitMod < 70 
                            ? "bg-red-500/10 text-brand-danger border-red-500/25" 
                            : "bg-emerald-500/10 text-brand-secondary border-emerald-500/25"
                        }`}>
                          {suitMod < 70 ? "Soil Drought Stress" : crop.limiting}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </motion.div>
        )}

        {/* GOVERNMENT ANALYTICS (GNN DIFFUSIONS) */}
        {activeTab === "government" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div className="flex justify-between items-center border-b border-slate-800 pb-4">
              <div>
                <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Vidarbha Policy Analytics</span>
                <h2 className="text-3xl font-black text-brand-textLight">Government Risk analytics Grid</h2>
              </div>
              
              <div className="flex items-center gap-2">
                <span className="text-xs text-brand-textMuted bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg">
                  Contagion: **GAT Sparse-Multihead Attention**
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Districts matrix */}
              <div className="lg:col-span-2 glass-panel rounded-2xl border border-slate-800 overflow-hidden">
                <div className="p-4 border-b border-slate-800 bg-slate-900/40 flex justify-between items-center">
                  <h3 className="text-xs font-bold text-brand-textLight uppercase tracking-wider">District Vulnerability Parameters</h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[11px] border-collapse">
                    <thead>
                      <tr className="bg-slate-900/60 text-brand-textMuted uppercase font-bold tracking-wider border-b border-slate-800">
                        <th className="p-3.5">District</th>
                        <th className="p-3.5">Drought Severity</th>
                        <th className="p-3.5">Flood Hazard</th>
                        <th className="p-3.5">Yield reduction</th>
                        <th className="p-3.5">GNN Spatial Contagion</th>
                        <th className="p-3.5">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80">
                      {DISTRICT_COMPARISON_MATRIX.map((d) => (
                        <tr key={d.name} className="hover:bg-slate-900/30 transition-all">
                          <td className="p-3.5 font-bold text-brand-textLight">{d.name}</td>
                          <td className="p-3.5">
                            <span className={`px-2 py-0.5 rounded font-semibold text-[10px] ${
                              d.droughtScore > 75 
                                ? "bg-red-500/10 text-brand-danger border border-red-500/25" 
                                : "bg-amber-500/10 text-brand-warning border border-amber-500/25"
                            }`}>
                              {d.droughtScore}% Severe
                            </span>
                          </td>
                          <td className="p-3.5">
                            <span className={`px-2 py-0.5 rounded font-semibold text-[10px] ${
                              d.floodScore > 25 
                                ? "bg-red-500/10 text-brand-danger border border-red-500/25" 
                                : "bg-cyan-500/10 text-brand-primary border border-cyan-500/25"
                            }`}>
                              {d.floodScore}% Risk
                            </span>
                          </td>
                          <td className="p-3.5 font-bold text-brand-textLight">{d.yieldLoss}%</td>
                          <td className="p-3.5">
                            <div className="flex items-center gap-2">
                              <div className="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                                <div className="bg-brand-primary h-full" style={{ width: `${d.droughtScore * 0.8}%` }}></div>
                              </div>
                              <span className="font-mono">{Math.round(d.droughtScore * 0.25)}%</span>
                            </div>
                          </td>
                          <td className="p-3.5">
                            <button 
                              onClick={() => {
                                setSelectedDistrict(d.name);
                                alert(`Triggering alert dispatch dialog for ${d.name}`);
                              }}
                              className="bg-slate-900 border border-slate-700 hover:border-brand-primary hover:text-brand-primary px-2.5 py-1 rounded text-[10px] font-bold transition-all"
                            >
                              Inspect
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* District comparison panel */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
                <div>
                  <h3 className="text-sm font-bold text-brand-textLight mb-4 flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-brand-primary" /> District Comparative Matrix
                  </h3>
                  
                  <div className="space-y-4">
                    <div>
                      <label className="text-xs text-brand-textMuted block mb-1">Select Region A</label>
                      <select
                        value={compDistrictA}
                        onChange={(e) => setCompDistrictA(e.target.value)}
                        className="w-full bg-brand-darker border border-slate-700 rounded-lg p-2 text-xs text-brand-textLight"
                      >
                        {DISTRICTS_LIST.map(d => <option key={d} value={d}>{d}</option>)}
                      </select>
                    </div>

                    <div>
                      <label className="text-xs text-brand-textMuted block mb-1">Select Region B</label>
                      <select
                        value={compDistrictB}
                        onChange={(e) => setCompDistrictB(e.target.value)}
                        className="w-full bg-brand-darker border border-slate-700 rounded-lg p-2 text-xs text-brand-textLight"
                      >
                        {DISTRICTS_LIST.map(d => <option key={d} value={d}>{d}</option>)}
                      </select>
                    </div>
                  </div>

                  {/* Radar comparisons */}
                  <div className="h-60 w-full mt-6">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarCompareData}>
                        <PolarGrid stroke="#1e293b" />
                        <PolarAngleAxis dataKey="subject" stroke="#94a3b8" fontSize={9} />
                        <PolarRadiusAxis stroke="#1e293b" fontSize={8} />
                        <Radar name={compDistrictA} dataKey={compDistrictA} stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.2} />
                        <Radar name={compDistrictB} dataKey={compDistrictB} stroke="#ec4899" fill="#ec4899" fillOpacity={0.2} />
                        <Legend wrapperStyle={{ fontSize: 10 }} />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="p-3 bg-slate-900/30 rounded-xl border border-slate-800/40 text-[10px] text-brand-textMuted leading-relaxed mt-4">
                  Radar charts compare multi-variate remote sensing outputs (NDVI, soil moisture, and GNN diffusion scores) between selected districts.
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* CROP INSURANCE PORTAL */}
        {activeTab === "insurance" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div>
              <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Actuarial Risk Indexes</span>
              <h2 className="text-3xl font-black text-brand-textLight">Crop Insurance Risk Panel</h2>
              <p className="text-brand-textMuted text-xs mt-1">PMFBY Weather Index options and historical claim correlations.</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="glass-panel p-6 rounded-2xl border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-brand-primary block">Expected Loss claim ratio</span>
                <span className="text-3xl font-extrabold text-brand-textLight mt-2 block">1.82 Loss Index</span>
                <p className="text-brand-textMuted text-xs mt-2 leading-relaxed">
                  Severe precipitation deficits are projected to trigger pay-out thresholds across Buldhana and Akola.
                </p>
              </div>

              <div className="glass-panel p-5 rounded-2xl border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-brand-primary block">Vegetative Crop stress</span>
                <span className="text-3xl font-extrabold text-brand-danger mt-2 block">38.4% Wilt Rate</span>
                <p className="text-brand-textMuted text-xs mt-2 leading-relaxed">
                  Cotton canopy index in Yavatmal registered 38.4% water stress deficits, accelerating claims likelihood.
                </p>
              </div>

              <div className="glass-panel p-5 rounded-2xl border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-brand-primary block">Active Policy Coverage</span>
                <span className="text-3xl font-extrabold text-brand-secondary mt-2 block">₹14.2 Crore</span>
                <p className="text-brand-textMuted text-xs mt-2 leading-relaxed">
                  Total sum assured across PMFBY weather index portfolios for Kharif/Rabi cotton programs.
                </p>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-800">
              <h3 className="text-sm font-bold text-brand-textLight mb-6">Historical Anomaly Indexes & Claims Correlation</h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={HISTORICAL_DECADAL_DATA}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="decade" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" />
                    <Tooltip contentStyle={{ backgroundColor: "#0a0f1d", borderColor: "#1e293b" }} />
                    <Legend />
                    <Line type="monotone" dataKey="anomaly" stroke="#ef4444" strokeWidth={2} name="Temperature Anomaly (°C)" />
                    <Line type="monotone" dataKey="rainfall" stroke="#06b6d4" strokeWidth={2} name="Rainfall Deficit Scale" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </motion.div>
        )}

        {/* EXPLAINABLE AI (XAI) */}
        {activeTab === "explainability" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div>
              <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Auditable Machine Learning</span>
              <h2 className="text-3xl font-black text-brand-textLight">Explainable AI (XAI) & SHAP Dashboard</h2>
              <p className="text-brand-textMuted text-xs mt-1">Exposing feature weight vectors, force plots, and local waterfall graphs.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Sliders for explainability simulation */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
                <h3 className="text-xs uppercase font-extrabold text-brand-primary tracking-widest mb-2">Adjust Local Parameters</h3>
                
                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Predicted Yield:</span>
                    <span className="font-bold text-brand-textLight">{exYield} t/ha</span>
                  </label>
                  <input 
                    type="range" min="1.0" max="4.0" step="0.05" 
                    value={exYield} onChange={(e) => setExYield(Number(e.target.value))}
                    className="w-full accent-cyan-500 mt-2 bg-slate-800"
                  />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Drought SPI Index:</span>
                    <span className="font-bold text-brand-textLight">{exDrought}</span>
                  </label>
                  <input 
                    type="range" min="-3.0" max="3.0" step="0.1" 
                    value={exDrought} onChange={(e) => setExDrought(Number(e.target.value))}
                    className="w-full accent-cyan-500 mt-2 bg-slate-800"
                  />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Soil Moisture:</span>
                    <span className="font-bold text-brand-textLight">{exMoisture}%</span>
                  </label>
                  <input 
                    type="range" min="10" max="80" step="1" 
                    value={exMoisture} onChange={(e) => setExMoisture(Number(e.target.value))}
                    className="w-full accent-cyan-500 mt-2 bg-slate-800"
                  />
                </div>

                <div>
                  <label className="text-xs text-brand-textMuted flex justify-between">
                    <span>Temp Anomaly:</span>
                    <span className="font-bold text-brand-textLight">+{exTempAnom}°C</span>
                  </label>
                  <input 
                    type="range" min="0" max="5.0" step="0.1" 
                    value={exTempAnom} onChange={(e) => setExTempAnom(Number(e.target.value))}
                    className="w-full accent-cyan-500 mt-2 bg-slate-800"
                  />
                </div>
              </div>

              {/* Waterfall chart */}
              <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800">
                <h3 className="text-sm font-bold text-brand-textLight mb-6">Local SHAP Waterfall (Yield Predictions)</h3>
                
                <div className="space-y-4">
                  {waterfallData.map((item, idx) => {
                    const absVal = Math.abs(item.value);
                    const percent = Math.min(100, (absVal / 3.0) * 100);
                    const isPositive = item.value >= 0;
                    
                    return (
                      <div key={idx} className="flex items-center gap-4 text-xs">
                        <div className="w-36 font-semibold text-brand-textLight truncate">{item.name}</div>
                        <div className="w-12 text-brand-textMuted font-mono">
                          {idx === 0 || idx === waterfallData.length - 1 
                            ? item.value.toFixed(2) 
                            : `${isPositive ? "+" : ""}${item.value.toFixed(2)}`}
                        </div>
                        <div className="flex-1 h-6 bg-slate-900/50 rounded-md relative overflow-hidden border border-slate-800/60">
                          <div 
                            className="h-full rounded-md transition-all duration-300"
                            style={{ 
                              width: `${percent}%`, 
                              backgroundColor: item.color,
                              marginLeft: idx === 0 || idx === waterfallData.length - 1 ? "0%" : isPositive ? "40%" : `${40 - percent}%`
                            }}
                          ></div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="h-[1px] bg-slate-800 my-4" />
                <div className="text-xs text-brand-textMuted leading-relaxed">
                  <span className="font-bold text-brand-textLight block mb-1">Natural Language Explanation</span>
                  Drought risk in {selectedDistrict} increased due to lower rainfall (SPI: {exDrought}), declining vegetation (NDVI), and elevated temperature stress (+{exTempAnom}°C).
                </div>
              </div>
            </div>

            {/* Global SHAP Weights */}
            <div className="glass-panel p-6 rounded-2xl border border-slate-800">
              <h3 className="text-sm font-bold text-brand-textLight mb-6">Global Model Feature Importance (SHAP aggregate weights)</h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={GLOBAL_IMPORTANCE_DATA} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis type="number" stroke="#94a3b8" />
                    <YAxis dataKey="name" type="category" stroke="#94a3b8" width={150} />
                    <Tooltip contentStyle={{ backgroundColor: "#0a0f1d", borderColor: "#1e293b" }} />
                    <Bar dataKey="value" name="SHAP importance weight" fill="#06b6d4" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </motion.div>
        )}

        {/* SYSTEM ADMIN PANEL & MLOPS RETRAINING */}
        {activeTab === "admin" && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            className="space-y-6"
          >
            <div className="flex justify-between items-center border-b border-slate-800 pb-4">
              <div>
                <span className="text-xs uppercase font-extrabold tracking-widest text-brand-primary">Platform Control Center</span>
                <h2 className="text-3xl font-black text-brand-textLight">System Administration & ML Registry</h2>
              </div>

              {/* Retrain Action */}
              <button
                onClick={handleRetrain}
                disabled={isRetraining}
                className="flex items-center gap-2 bg-gradient-to-r from-brand-primary to-brand-secondary text-brand-darker hover:brightness-110 px-4 py-2.5 rounded-lg text-xs font-extrabold tracking-wide transition-all shadow-glow disabled:opacity-50"
              >
                <RefreshCw className={`w-4 h-4 ${isRetraining ? "animate-spin" : ""}`} />
                {isRetraining ? "Retraining Pipelines..." : "Run ML Pipeline Retrain"}
              </button>
            </div>

            {/* Retrain success banner */}
            {retrainSuccess && (
              <div className="bg-emerald-500/10 border border-emerald-500/30 p-4 rounded-xl text-brand-secondary text-xs flex items-center gap-2">
                <CheckCircle className="w-5 h-5" />
                Models retrained successfully! 7 models benchmarked and Ensemble model registry targets updated in database.
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Benchmarks table */}
              <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800">
                <h3 className="text-sm font-bold text-brand-textLight mb-6">Active Model Registry & Cross-Validation Benchmarks</h3>
                
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-slate-900/60 text-brand-textMuted uppercase font-bold tracking-wider border-b border-slate-800">
                        <th className="p-3">Model Engine</th>
                        <th className="p-3">RMSE</th>
                        <th className="p-3">MAE</th>
                        <th className="p-3">MAPE</th>
                        <th className="p-3">R² Score</th>
                        <th className="p-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 text-brand-textMuted">
                      {ENSEMBLE_BENCHMARKS.map((m) => (
                        <tr key={m.name} className="hover:bg-slate-900/30">
                          <td className="p-3 font-bold text-brand-textLight">{m.name}</td>
                          <td className="p-3">{m.rmse}</td>
                          <td className="p-3">{m.mae}</td>
                          <td className="p-3">{m.mape}%</td>
                          <td className="p-3 font-semibold text-brand-primary">{m.r2}</td>
                          <td className="p-3">
                            <span className="px-2 py-0.5 rounded-full text-[9px] font-bold bg-emerald-500/10 text-brand-secondary border border-emerald-500/20">
                              Active
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Twilio Warning trigger */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between">
                <div className="space-y-4">
                  <h3 className="text-sm font-bold text-brand-textLight">Twilio Emergency Alert Dispatcher</h3>
                  
                  <div>
                    <label className="text-xs text-brand-textMuted block mb-1">Target Phone Number</label>
                    <input 
                      type="text" 
                      value={alertPhone} 
                      onChange={(e) => setAlertPhone(e.target.value)}
                      className="w-full bg-brand-darker border border-slate-700/80 rounded-lg p-2 text-xs text-brand-textLight focus:outline-none focus:border-brand-primary"
                    />
                  </div>

                  <div>
                    <label className="text-xs text-brand-textMuted block mb-1">Warning Category</label>
                    <select
                      value={alertType}
                      onChange={(e) => setAlertType(e.target.value)}
                      className="w-full bg-brand-darker border border-slate-700/80 rounded-lg p-2 text-xs text-brand-textLight focus:outline-none focus:border-brand-primary"
                    >
                      <option value="Heavy Rainfall">Heavy Rainfall Warning</option>
                      <option value="Drought Warning">Severe Drought Advisory</option>
                      <option value="Flood Warning">High Flood Risk Warning</option>
                      <option value="Crop Disease Climate conditions">Fungal Crop Disease Advisory</option>
                    </select>
                  </div>

                  <div>
                    <label className="text-xs text-brand-textMuted block mb-1">Language Option</label>
                    <div className="flex gap-2">
                      {(["English", "Hindi", "Marathi"] as const).map((l) => (
                        <button
                          key={l}
                          onClick={() => setLang(l)}
                          className={`flex-1 py-1 text-[10px] font-bold rounded border transition-all ${
                            lang === l 
                              ? "bg-brand-primary text-brand-darker border-brand-primary shadow-glow" 
                              : "text-brand-textMuted border-slate-800 hover:text-brand-textLight"
                          }`}
                        >
                          {l}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800">
                    <span className="text-[10px] uppercase font-bold text-brand-primary block mb-1">SMS Payload Preview</span>
                    <p className="text-[11px] text-brand-textMuted italic leading-relaxed">
                      "{activeWarningText}"
                    </p>
                  </div>
                </div>

                <button
                  onClick={handleSendAlert}
                  disabled={isAlertSending}
                  className="w-full mt-6 bg-brand-primary text-brand-darker hover:brightness-110 text-xs font-bold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all"
                >
                  <Send className="w-3.5 h-3.5" />
                  {isAlertSending ? "Sending..." : "Dispatch Broadcast Alert"}
                </button>
              </div>
            </div>

            {/* Alert Logs */}
            {alertSentLog.length > 0 && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-2">
                <span className="text-[10px] uppercase font-bold text-brand-textMuted tracking-wider block">Sent alert history log</span>
                <div className="space-y-1.5 max-h-36 overflow-y-auto">
                  {alertSentLog.map((log, idx) => (
                    <div key={idx} className="text-xs font-mono text-brand-secondary p-1 border-b border-slate-800/40">
                      {log}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
