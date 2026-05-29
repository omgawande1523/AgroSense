import React, { useState, useEffect } from "react";
import { Sidebar } from "./components/Sidebar";
import { Dashboards } from "./pages/Dashboards";
import { Cloud, HelpCircle } from "lucide-react";

export default function App() {
  const [activeTab, setActiveTab] = useState<string>("executive");
  const [selectedDistrict, setSelectedDistrict] = useState<string>("Nagpur");
  const [userRole, setUserRole] = useState<string>("Admin");
  const [fullName, setFullName] = useState<string>("System Administrator");

  // Sync user profile names based on role selection
  useEffect(() => {
    switch (userRole) {
      case "Admin":
        setFullName("System Administrator");
        break;
      case "Farmer":
        setFullName("Ramesh Patil");
        break;
      case "Government Official":
        setFullName("MAHADBT Analyst");
        break;
      case "Insurance Company":
        setFullName("AIC Insurance Officer");
        break;
      case "Researcher":
        setFullName("Dr. Anil Deshmukh");
        break;
    }
  }, [userRole]);

  return (
    <div className="min-h-screen bg-brand-darker flex text-brand-textLight">
      {/* Sidebar Navigation */}
      <Sidebar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        userRole={userRole} 
        setUserRole={setUserRole} 
        fullName={fullName} 
      />

      {/* Main Content Layout */}
      <div className="flex-1 pl-72 flex flex-col min-h-screen">
        {/* Top Navbar Header */}
        <header className="h-16 px-8 border-b border-slate-800/80 bg-brand-dark/40 backdrop-blur-md flex items-center justify-between sticky top-0 z-10">
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase font-bold text-brand-primary tracking-widest bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
              Active District
            </span>
            <span className="text-xs font-semibold text-brand-textLight">
              {selectedDistrict}, Maharashtra
            </span>
          </div>

          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5 text-brand-textMuted bg-slate-900/60 px-3 py-1 rounded-md border border-slate-800">
              <Cloud className="w-3.5 h-3.5 text-cyan-400" />
              <span>Monsoon Season Indicator Active</span>
            </div>
            
            <a 
              href="#docs" 
              onClick={(e) => {
                e.preventDefault();
                alert("Opening AgroSense AI Platform Documentation Manual...");
              }}
              className="flex items-center gap-1 text-brand-textMuted hover:text-brand-primary transition-all font-semibold"
            >
              <HelpCircle className="w-3.5 h-3.5" />
              Docs
            </a>
          </div>
        </header>

        {/* Dashboard Panels */}
        <main className="flex-grow flex flex-col">
          <Dashboards 
            activeTab={activeTab} 
            selectedDistrict={selectedDistrict} 
            setSelectedDistrict={setSelectedDistrict} 
            userRole={userRole} 
          />
        </main>
      </div>
    </div>
  );
}
