import React from "react";
import { 
  LayoutDashboard, CloudRain, ShieldAlert, Tractor, Building, 
  MapPin, HelpCircle, User, LogOut, Settings, Award
} from "lucide-react";

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  userRole: string;
  setUserRole: (role: string) => void;
  fullName: string;
}

const ALL_TABS = [
  { id: "executive", label: "Executive Summary", icon: LayoutDashboard, roles: ["Admin", "Researcher", "Government Official", "Insurance Company", "Farmer"] },
  { id: "forecast", label: "Forecast Center", icon: CloudRain, roles: ["Admin", "Researcher", "Government Official", "Farmer"] },
  { id: "crops", label: "Crop Yield Forecast", icon: Tractor, roles: ["Admin", "Researcher", "Farmer", "Insurance Company"] },
  { id: "government", label: "Government Analytics", icon: Building, roles: ["Admin", "Researcher", "Government Official"] },
  { id: "insurance", label: "Crop Insurance Portal", icon: Award, roles: ["Admin", "Researcher", "Insurance Company"] },
  { id: "explainability", label: "Explainable AI (XAI)", icon: HelpCircle, roles: ["Admin", "Researcher", "Insurance Company", "Government Official"] },
  { id: "admin", label: "System Admin Panel", icon: Settings, roles: ["Admin", "Researcher"] }
];

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeTab, 
  setActiveTab, 
  userRole, 
  setUserRole, 
  fullName 
}) => {
  const visibleTabs = ALL_TABS.filter(tab => tab.roles.includes(userRole));

  return (
    <aside className="w-72 bg-brand-dark glass-panel border-r border-slate-800 flex flex-col h-screen fixed left-0 top-0 z-20">
      {/* Brand Header */}
      <div className="p-6 border-b border-slate-800 flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-gradient-to-tr from-brand-primary to-brand-secondary flex items-center justify-center shadow-glow">
          <span className="font-extrabold text-brand-darker text-lg">AS</span>
        </div>
        <div>
          <h1 className="font-extrabold text-lg text-brand-textLight tracking-tight">AgroSense AI</h1>
          <span className="text-[10px] uppercase font-bold text-brand-primary tracking-widest">Vidarbha Platform</span>
        </div>
      </div>

      {/* Role Switcher (Stakeholder Simulation Box) */}
      <div className="p-4 mx-4 my-4 bg-slate-900/60 rounded-xl border border-slate-800/80">
        <label className="text-[10px] uppercase font-bold text-brand-textMuted tracking-wider block mb-1">
          Simulated Stakeholder
        </label>
        <select 
          value={userRole} 
          onChange={(e) => {
            setUserRole(e.target.value);
            // Default to executive when swapping roles
            setActiveTab("executive");
          }}
          className="w-full bg-brand-darker border border-slate-700/80 text-brand-textLight text-xs rounded-lg p-2 focus:outline-none focus:border-brand-primary"
        >
          <option value="Admin">Platform Admin</option>
          <option value="Farmer">Farmer (Ramesh)</option>
          <option value="Government Official">Government Official</option>
          <option value="Insurance Company">Insurance Underwriter</option>
          <option value="Researcher">Agri-Researcher</option>
        </select>
      </div>

      {/* Navigation items */}
      <nav className="flex-1 px-4 py-2 space-y-1 overflow-y-auto">
        {visibleTabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-xs font-semibold tracking-wide transition-all ${
                isActive 
                  ? "bg-gradient-to-r from-brand-primary/10 to-brand-secondary/5 text-brand-primary border-l-2 border-brand-primary shadow-glow" 
                  : "text-brand-textMuted hover:bg-slate-900/40 hover:text-brand-textLight"
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? "text-brand-primary" : ""}`} />
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* User Footer Profile */}
      <div className="p-4 border-t border-slate-800/80 bg-brand-darker/60 flex items-center gap-3">
        <div className="w-9 h-9 rounded-full bg-slate-800 flex items-center justify-center border border-slate-700">
          <User className="w-4 h-4 text-brand-primary" />
        </div>
        <div className="flex-1 overflow-hidden">
          <h4 className="text-xs font-bold text-brand-textLight truncate">{fullName}</h4>
          <span className="text-[10px] text-brand-textMuted capitalize block">{userRole.toLowerCase()}</span>
        </div>
        <button 
          onClick={() => alert("Simulating system logout")}
          title="Sign Out" 
          className="p-1.5 rounded-lg text-brand-textMuted hover:text-brand-danger hover:bg-slate-900/60 transition-all"
        >
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </aside>
  );
};
