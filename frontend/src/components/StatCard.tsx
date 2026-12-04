import React from 'react';
export default function StatCard({label,value,icon:Icon,accent}){return <div className="stat-card"><div className={`stat-icon ${accent||''}`}><Icon size={17}/></div><div><div className="stat-value">{value}</div><div className="stat-label">{label}</div></div></div>}
