"use client";

import { useEffect, useState, useMemo } from 'react';
import { useParams, useRouter } from 'next/navigation';
import axios from 'axios';
import { 
  Loader2, CheckCircle, XCircle, Download, FileJson, 
  ChevronRight, Activity, Cpu, Layers, ShieldAlert,
  Server, Database, Network, GitPullRequest, Workflow as WorkflowIcon,
  Users, AlertTriangle, ListChecks, PlayCircle, Settings, Target, Info
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { ReactFlow, Background, Controls, Node, Edge } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import dagre from 'dagre';

// --- Interfaces ---
interface Stage { name: string; status: "pending" | "active" | "completed"; }
interface ProjectStatus { project_id: string; status: string; progress: number; current_stage: string; stages: Stage[]; error_message?: string; }

interface Project { id: string; name: string; status: string; created_at: string; enterprise_blueprint?: any; generation_mode?: string; }

const TABS = ["Overview", "BA User Stories", "Architecture", "Domain & DB", "APIs & Auth", "Workflows", "Stories & Jira", "Risks & Complexity", "Observability"];

export default function ProjectPage() {
  const params = useParams();
  const id = params.id as string;
  const [project, setProject] = useState<Project | null>(null);
  const [status, setStatus] = useState<ProjectStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState(TABS[0]);
  const [isCancelModalOpen, setIsCancelModalOpen] = useState(false);
  const router = useRouter();

  // Setup SSE
  useEffect(() => {
    const sseUrl = `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/project/${id}/stream`;
    const eventSource = new EventSource(sseUrl);

    eventSource.onmessage = (event) => {
      try {
        const data: ProjectStatus = JSON.parse(event.data);
        setStatus(data);
        if (data.status === "error" || data.status === "failed") {
          setError(data.error_message || "An error occurred during processing.");
          eventSource.close();
        }
        if (data.progress >= 100 && data.status === "completed") {
          eventSource.close();
          fetchFinalProject();
        }
      } catch (e) {
        console.error("Failed to parse SSE event", e);
      }
    };
    return () => eventSource.close();
  }, [id]);

  const fetchFinalProject = async () => {
    try {
      const res = await axios.get(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/project/${id}`);
      setProject(res.data);
    } catch (err: any) {
      setError("Could not load final project data.");
    }
  };

  const confirmCancel = async () => {
    setIsCancelModalOpen(false);
    try {
      await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/project/${id}/cancel`);
      router.push('/');
    } catch (err: any) {
      console.error("Failed to cancel pipeline", err);
      router.push('/'); // Still route back to home even if backend errors, user wants to leave.
    }
  };

  const handleCancel = () => {
    setIsCancelModalOpen(true);
  };

  const handleExportJSON = () => {
    if (!project?.enterprise_blueprint?.delivery_planning?.jira_payload) return;
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(project.enterprise_blueprint.delivery_planning.jira_payload, null, 2));
    const downloadAnchorNode = document.createElement('a');
    downloadAnchorNode.setAttribute("href", dataStr);
    downloadAnchorNode.setAttribute("download", `jira-import-${project.id}.json`);
    document.body.appendChild(downloadAnchorNode);
    downloadAnchorNode.click();
    downloadAnchorNode.remove();
  };

  // Process Architecture Graph Nodes
  const { archNodes, archEdges } = useMemo(() => {
    const sysDesign = project?.enterprise_blueprint?.system_design;
    if (!sysDesign?.architecture_nodes) return { archNodes: [], archEdges: [] };
    const nodes: Node[] = sysDesign.architecture_nodes.map((n: any, i: number) => ({
      id: n.name,
      position: { x: 250 * (i % 3), y: 150 * Math.floor(i / 3) },
      data: { label: `${n.name} (${n.technology_recommendation})` },
      style: { background: '#1e1e1e', color: 'white', border: '1px solid #333', borderRadius: '8px', padding: '10px' }
    }));
    const edges: Edge[] = [];
    
    // First attempt: try to parse AI generated relationships
    if (sysDesign?.service_relationships && Array.isArray(sysDesign.service_relationships)) {
      sysDesign.service_relationships.forEach((rel: string, idx: number) => {
        const parts = rel.split('->').map((s: string) => s.trim());
        if (parts.length >= 2) {
          const sourceNode = nodes.find(n => n.id.toLowerCase().includes(parts[0].toLowerCase()) || parts[0].toLowerCase().includes(n.id.toLowerCase()));
          const targetNode = nodes.find(n => n.id.toLowerCase().includes(parts[1].toLowerCase()) || parts[1].toLowerCase().includes(n.id.toLowerCase()));
          
          if (sourceNode && targetNode) {
            edges.push({
              id: `e-${idx}`,
              source: sourceNode.id,
              target: targetNode.id,
              type: 'smoothstep',
              animated: true,
              style: { stroke: '#4caf50', strokeWidth: 2 }
            });
          }
        }
      });
    }

    // Fallback 1: If no edges could be parsed at all, just connect them sequentially
    if (edges.length === 0 && nodes.length > 1) {
      for (let i = 0; i < nodes.length - 1; i++) {
        edges.push({
          id: `e-fallback-${i}`,
          source: nodes[i].id,
          target: nodes[i+1].id,
          type: 'smoothstep',
          animated: true,
          style: { stroke: '#888', strokeWidth: 1, strokeDasharray: '5 5' }
        });
      }
    }

    // Fallback 2: Connect orphaned/isolated nodes to the main graph
    const connectedNodeIds = new Set<string>();
    edges.forEach(e => {
      connectedNodeIds.add(e.source);
      connectedNodeIds.add(e.target);
    });

    const coreNode = nodes.find(n => connectedNodeIds.has(n.id)) || nodes[0];
    
    if (coreNode) {
      nodes.forEach((node, idx) => {
        if (!connectedNodeIds.has(node.id) && node.id !== coreNode.id) {
          const nameLower = node.id.toLowerCase();
          const isIngress = nameLower.includes('gateway') || nameLower.includes('cdn') || nameLower.includes('load balancer') || nameLower.includes('proxy');
          
          edges.push({
            id: `e-isolated-${idx}`,
            source: isIngress ? node.id : coreNode.id,
            target: isIngress ? coreNode.id : node.id,
            type: 'smoothstep',
            animated: true,
            style: { stroke: '#2196f3', strokeWidth: 1.5, strokeDasharray: '4 4' } // Blue dashed lines for inferred connections
          });
        }
      });
    }
    
    // Layout with Dagre
    const dagreGraph = new dagre.graphlib.Graph();
    dagreGraph.setDefaultEdgeLabel(() => ({}));
    dagreGraph.setGraph({ rankdir: 'TB', ranksep: 120, nodesep: 150 });
    
    nodes.forEach((node) => {
      dagreGraph.setNode(node.id, { width: 250, height: 100 });
    });
    edges.forEach((edge) => {
      dagreGraph.setEdge(edge.source, edge.target);
    });
    
    dagre.layout(dagreGraph);
    
    const layoutedNodes = nodes.map((node) => {
      const nodeWithPosition = dagreGraph.node(node.id);
      return {
        ...node,
        targetPosition: 'top' as any,
        sourcePosition: 'bottom' as any,
        position: {
          x: nodeWithPosition.x - 250 / 2,
          y: nodeWithPosition.y - 100 / 2,
        },
      };
    });
    
    return { archNodes: layoutedNodes, archEdges: edges };
  }, [project]);

  if (error) return <div className="min-h-screen flex items-center justify-center bg-background"><div className="p-8 border border-destructive bg-destructive/10 rounded-2xl text-center"><XCircle className="w-16 h-16 text-destructive mx-auto mb-4" /><h2 className="text-2xl font-bold mb-2">Processing Failed</h2><p>{error}</p></div></div>;

  if (!project && (!status || status.progress < 100)) return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-4">
      {isCancelModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="bg-card border border-border p-8 rounded-2xl max-w-sm w-full shadow-2xl animate-in zoom-in-95">
            <h3 className="text-2xl font-bold mb-3 text-foreground flex items-center"><XCircle className="w-6 h-6 mr-2 text-destructive"/> Abort Pipeline?</h3>
            <p className="text-muted-foreground mb-8 text-sm">Are you sure you want to cancel AI generation? All unsaved progress for this project will be lost.</p>
            <div className="flex justify-end space-x-3">
              <button onClick={() => setIsCancelModalOpen(false)} className="px-4 py-2 rounded-lg bg-secondary text-secondary-foreground hover:bg-secondary/80 text-sm font-semibold transition-colors">Resume</button>
              <button onClick={confirmCancel} className="px-4 py-2 bg-destructive text-destructive-foreground rounded-lg text-sm font-semibold hover:bg-destructive/90 transition-colors">Yes, Abort</button>
            </div>
          </div>
        </div>
      )}
      <div className="w-full max-w-3xl space-y-12">
        <h1 className="text-4xl font-extrabold tracking-tight text-center">Engineering Pipeline Running</h1>
        <div className="bg-card border border-border rounded-2xl p-8 shadow-xl">
          <div className="flex justify-between items-end mb-4">
            <span className="text-sm font-semibold text-muted-foreground">Progress</span>
            <div className="flex items-center space-x-4">
              <span className="text-3xl font-bold text-primary">{status?.progress || 0}%</span>
              <button 
                onClick={handleCancel} 
                className="text-red-500 hover:bg-red-500/10 p-2 rounded-full transition-colors flex items-center justify-center" 
                title="Cancel Pipeline"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
          </div>
          <div className="w-full h-3 bg-secondary rounded-full overflow-hidden mb-8">
            <motion.div className="h-full bg-primary" animate={{ width: `${status?.progress || 0}%` }} transition={{ duration: 0.5 }} />
          </div>
          <div className="space-y-4 max-h-[40vh] overflow-y-auto pr-4">
            {(status?.stages || []).map((stage, i) => (
              <div key={i} className={`flex items-center space-x-4 ${stage.status === 'pending' ? 'opacity-50' : ''}`}>
                {stage.status === 'completed' ? <CheckCircle className="text-green-500" /> : stage.status === 'active' ? <Loader2 className="animate-spin text-primary" /> : <div className="w-6 h-6 rounded-full border-2 border-muted" />}
                <h3 className={`text-lg ${stage.status === 'active' ? 'text-primary font-bold' : ''}`}>{stage.name}</h3>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );

  if (!project) return null;
  const blueprint = project.enterprise_blueprint;
  if (!blueprint) return <div className="p-24 text-center">No blueprint generated.</div>;

  const unifiedProduct = blueprint.unified_product;
  const solutionSizing = blueprint.solution_sizing;
  const systemDesign = blueprint.system_design;
  const delivery = blueprint.delivery_planning;
  const validation = blueprint.final_validation;
  const observability = blueprint.observability;

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      {/* Header */}
      <div className="bg-card border-b border-border py-6 px-8 flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-extrabold flex items-center tracking-tight">
            <Layers className="w-8 h-8 mr-3 text-primary"/> Enterprise Workspace 
            {observability?.generation_mode && <span className="ml-4 px-3 py-1 bg-purple-500/20 text-purple-400 border border-purple-500/30 rounded-full text-xs font-bold uppercase tracking-widest">{observability.generation_mode} Mode</span>}
          </h1>
          <p className="text-muted-foreground mt-1">Project ID: {project.id}</p>
        </div>
        <button onClick={handleExportJSON} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-md flex items-center">
          <Download className="w-4 h-4 mr-2"/> Export Jira Payload
        </button>
      </div>

      {/* Tabs */}
      <div className="border-b border-border px-8 pt-4 flex space-x-6 overflow-x-auto">
        {TABS.map(tab => (
          <button key={tab} onClick={() => setActiveTab(tab)} className={`pb-4 px-2 font-semibold whitespace-nowrap border-b-2 transition-colors ${activeTab === tab ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground'}`}>
            {tab}
          </button>
        ))}
      </div>

      {/* Content Area */}
      <div className="flex-1 p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto space-y-12">
          
          {/* OVERVIEW TAB */}
          {activeTab === "Overview" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-2xl font-bold">Product Summary</h2>
              <p className="text-lg text-muted-foreground bg-card p-6 rounded-xl border border-border">{unifiedProduct?.product_summary || "No summary provided."}</p>
              
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div className="bg-card p-6 rounded-xl border border-border"><Activity className="text-blue-500 mb-2"/><p className="text-sm text-muted-foreground">Product Scale</p><h3 className="text-2xl font-bold capitalize">{solutionSizing?.product_scale || "Unknown"}</h3></div>
                <div className="bg-card p-6 rounded-xl border border-border"><Cpu className="text-orange-500 mb-2"/><p className="text-sm text-muted-foreground">Est. Sprints</p><h3 className="text-2xl font-bold">{solutionSizing ? `${solutionSizing.estimated_sprints_min}-${solutionSizing.estimated_sprints_max}` : "?"}</h3></div>
                <div className="bg-card p-6 rounded-xl border border-border"><Users className="text-green-500 mb-2"/><p className="text-sm text-muted-foreground">Team Size</p><h3 className="text-2xl font-bold">{solutionSizing ? `${solutionSizing.estimated_engineers_min}-${solutionSizing.estimated_engineers_max}` : "?"} Eng</h3></div>
                <div className="bg-card p-6 rounded-xl border border-border"><Server className="text-purple-500 mb-2"/><p className="text-sm text-muted-foreground">Base Pattern</p><h3 className="text-xl font-bold">{systemDesign?.architecture_pattern || "Standard"}</h3></div>
              </div>
              
              {solutionSizing && (
                <div className="space-y-6">
                  <h3 className="font-bold text-2xl">Architecture Sizing & Validation</h3>
                  
                  {validation?.nodes_pruned?.length > 0 && (
                    <div className="bg-orange-500/10 border border-orange-500/30 p-4 rounded-xl flex items-start">
                      <AlertTriangle className="w-6 h-6 text-orange-500 mr-3 mt-1 shrink-0" />
                      <div>
                        <h4 className="font-bold text-orange-500">Hallucination / Overengineering Pruned</h4>
                        <p className="text-sm text-orange-400 mt-1">{validation.validation_reasoning}</p>
                      </div>
                    </div>
                  )}

                  <div className="grid md:grid-cols-2 gap-8">
                    <div className="bg-card p-6 rounded-xl border border-border space-y-4">
                      <h4 className="font-bold text-lg border-b border-border pb-2">Why This Architecture?</h4>
                      <p className="text-sm text-muted-foreground">{solutionSizing.architecture_reasoning}</p>
                      <h4 className="font-bold text-lg border-b border-border pb-2 mt-6">Future Scaling Path</h4>
                      <p className="text-sm text-muted-foreground">{solutionSizing.future_scaling_path}</p>
                    </div>
                    <div className="bg-card p-6 rounded-xl border border-border">
                      <h4 className="font-bold text-lg border-b border-border pb-2 mb-4">Feature Complexity Breakdown</h4>
                      <ul className="space-y-3">
                        {solutionSizing.feature_complexity_breakdown?.map((feat: any, i: number) => (
                          <li key={i} className="flex items-center justify-between">
                            <div>
                              <span className="font-semibold text-sm block">{feat.feature_name}</span>
                              <span className="text-xs text-muted-foreground">{feat.reasoning}</span>
                            </div>
                            <span className="px-2 py-1 bg-primary/20 text-primary rounded-md font-bold text-xs">+{feat.complexity_score}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* BA USER STORIES TAB */}
          {activeTab === "BA User Stories" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-3xl font-extrabold flex items-center"><Users className="mr-3 text-primary w-8 h-8"/> Business Analyst User Stories</h2>
              {!unifiedProduct?.ba_user_stories || unifiedProduct.ba_user_stories.length === 0 ? <p className="text-muted-foreground">No user stories generated.</p> : (
                <div className="space-y-8">
                  {unifiedProduct.ba_user_stories.map((story: any, i: number) => (
                    <div key={i} className="bg-card border border-border p-8 rounded-2xl shadow-xl">
                      <div className="flex items-center space-x-4 mb-6">
                        <div className="bg-primary/20 p-3 rounded-full"><Users className="text-primary w-6 h-6"/></div>
                        <div>
                          <h3 className="text-2xl font-bold">{story.story_name}</h3>
                          <p className="text-muted-foreground font-semibold">Persona: {story.persona}</p>
                        </div>
                      </div>
                      <div className="bg-secondary/40 p-6 rounded-xl border border-border mb-6">
                        <h4 className="text-sm uppercase text-muted-foreground font-bold mb-2 tracking-wider">User Story Statement</h4>
                        <p className="text-lg font-medium text-foreground italic">"{story.story_statement}"</p>
                      </div>
                      
                      <div className="grid md:grid-cols-2 gap-8 mb-6">
                        <div>
                          <h4 className="text-sm uppercase text-muted-foreground font-bold mb-4 tracking-wider flex items-center"><ShieldAlert className="w-4 h-4 mr-2"/> Business Rules</h4>
                          <ul className="space-y-3">
                            {story.business_rules?.map((rule: string, j: number) => (
                              <li key={j} className="flex items-start text-sm">
                                <div className="bg-orange-500/20 text-orange-500 w-5 h-5 rounded-full flex items-center justify-center text-xs shrink-0 mt-0.5 mr-3">!</div>
                                <span className="text-foreground/90">{rule}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                        <div>
                          <h4 className="text-sm uppercase text-muted-foreground font-bold mb-4 tracking-wider flex items-center"><CheckCircle className="w-4 h-4 mr-2"/> Acceptance Criteria (BDD)</h4>
                          <div className="space-y-3">
                            {story.acceptance_criteria?.map((ac: string, j: number) => (
                              <div key={j} className="bg-secondary/50 p-3 rounded-lg border border-border text-sm font-mono text-foreground/90">
                                {ac}
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>

                      {story.out_of_scope && story.out_of_scope.length > 0 && (
                        <div className="pt-6 border-t border-border">
                          <h4 className="text-sm uppercase text-muted-foreground font-bold mb-3 tracking-wider flex items-center"><XCircle className="w-4 h-4 mr-2 text-red-500"/> Out of Scope</h4>
                          <div className="flex flex-wrap gap-2">
                            {story.out_of_scope.map((item: string, j: number) => (
                              <span key={j} className="px-3 py-1 bg-red-500/10 text-red-400 border border-red-500/20 rounded-full text-xs font-semibold">
                                {item}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* ARCHITECTURE TAB */}
          {activeTab === "Architecture" && (
            <div className="space-y-8 h-[70vh] animate-in fade-in flex flex-col">
              <h2 className="text-2xl font-bold">System Architecture ({systemDesign?.architecture_pattern})</h2>
              {!systemDesign?.architecture_nodes || systemDesign.architecture_nodes.length === 0 ? (
                <div className="p-12 text-center text-muted-foreground bg-card border border-border rounded-xl">No architecture nodes generated. (Likely Quick Mode)</div>
              ) : (
                <div className="flex-1 bg-card border border-border rounded-xl overflow-hidden relative">
                  <ReactFlow nodes={archNodes} edges={archEdges} fitView>
                    <Background color="#333" gap={16} />
                    <Controls />
                  </ReactFlow>
                </div>
              )}
            </div>
          )}

          {/* DOMAIN & DB TAB */}
          {activeTab === "Domain & DB" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-2xl font-bold">Database Schema</h2>
              {!systemDesign?.db_schema || systemDesign.db_schema.length === 0 ? (
                <p className="text-muted-foreground">No DB schema generated.</p>
              ) : (
                <div className="grid md:grid-cols-2 gap-8">
                  {systemDesign.db_schema.map((table: any, i: number) => (
                    <div key={i} className="bg-card border border-border rounded-xl overflow-hidden">
                      <div className="bg-secondary/50 px-4 py-3 border-b border-border font-bold flex items-center"><Database className="mr-2 w-4 h-4 text-blue-500"/> {table.table_name}</div>
                      <div className="p-4 space-y-4">
                        <div>
                          <h4 className="text-xs uppercase text-muted-foreground font-bold mb-2">Columns</h4>
                          <ul className="text-sm font-mono space-y-1">
                            {table.columns.map((col: string, j: number) => <li key={j} className="text-foreground/80">- {col}</li>)}
                          </ul>
                        </div>
                        {table.relationships && table.relationships.length > 0 && (
                          <div className="pt-3 border-t border-border">
                            <h4 className="text-xs uppercase text-muted-foreground font-bold mb-2">Relationships</h4>
                            <ul className="text-sm font-mono space-y-1 text-orange-400">
                              {table.relationships.map((rel: string, j: number) => <li key={j}>→ {rel}</li>)}
                            </ul>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* APIS & AUTH TAB */}
          {activeTab === "APIs & Auth" && (
            <div className="space-y-12 animate-in fade-in">
              <div>
                <h2 className="text-2xl font-bold mb-6">REST Endpoints</h2>
                {!systemDesign?.api_contracts || systemDesign.api_contracts.length === 0 ? <p className="text-muted-foreground">No APIs generated.</p> : (
                  <div className="space-y-4">
                    {systemDesign.api_contracts.map((api: any, i: number) => (
                      <div key={i} className="bg-card border border-border rounded-xl p-6">
                        <div className="flex items-center mb-2">
                          <span className={`px-2 py-1 text-xs font-bold rounded mr-3 uppercase ${api.method?.toLowerCase() === 'get' ? 'bg-blue-500/20 text-blue-400' : api.method?.toLowerCase() === 'post' ? 'bg-green-500/20 text-green-400' : 'bg-orange-500/20 text-orange-400'}`}>{api.method || 'API'}</span>
                          <span className="font-mono text-lg">{api.path}</span>
                        </div>
                        <p className="text-muted-foreground">{api.description}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              
              <div>
                <h2 className="text-2xl font-bold mb-6">RBAC Policies</h2>
                {!systemDesign?.rbac_roles || systemDesign.rbac_roles.length === 0 ? <p className="text-muted-foreground">No roles generated.</p> : (
                  <div className="grid md:grid-cols-3 gap-6">
                    {systemDesign.rbac_roles.map((role: any, i: number) => (
                      <div key={i} className="bg-card border border-border p-6 rounded-xl">
                        <h3 className="font-bold text-lg mb-4 flex items-center"><Users className="mr-2 text-primary"/> Role: {role.role}</h3>
                        <ul className="space-y-2 text-sm text-muted-foreground">
                          {role.permissions?.map((perm: string, j: number) => (
                            <li key={j} className="flex items-start"><CheckCircle className="w-4 h-4 mr-2 text-green-500 shrink-0"/> {perm}</li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* WORKFLOWS TAB */}
          {activeTab === "Workflows" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-2xl font-bold flex items-center"><WorkflowIcon className="mr-3 text-primary w-6 h-6"/> Business Workflows</h2>
              {!systemDesign?.workflows || systemDesign.workflows.length === 0 ? <p className="text-muted-foreground">No workflows generated.</p> : (
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {systemDesign.workflows.map((state: any, i: number) => (
                    <div key={i} className="bg-card border border-border p-6 rounded-xl flex flex-col h-full">
                      <div className="flex justify-between items-start mb-4">
                        <h3 className="font-bold text-lg text-foreground">{state.state_name}</h3>
                      </div>
                      <div className="mb-4">
                        <p className="text-xs text-muted-foreground uppercase font-bold mb-1">Trigger</p>
                        <p className="text-sm font-semibold bg-secondary/50 p-2 rounded border border-border">{state.trigger}</p>
                      </div>
                      <div className="mt-auto pt-4 border-t border-border">
                        <p className="text-xs text-muted-foreground uppercase font-bold mb-2">Transitions To</p>
                        <div className="flex flex-wrap gap-2">
                          {state.transitions_to?.map((t: string, j: number) => (
                            <span key={j} className="text-xs px-2 py-1 bg-blue-500/10 text-blue-400 border border-blue-500/20 rounded-full flex items-center">
                              {t} <ChevronRight className="w-3 h-3 ml-1"/>
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* STORIES TAB */}
          {activeTab === "Stories & Jira" && (
            <div className="space-y-12 animate-in fade-in">
              <h2 className="text-3xl font-extrabold flex items-center"><Layers className="mr-3 text-primary w-8 h-8"/> Implementation Backlog</h2>
              {!delivery?.stories || delivery.stories.length === 0 ? <p className="text-muted-foreground">No stories generated.</p> : (
                <div className="grid gap-8">
                  {delivery.stories.map((story: any, i: number) => (
                    <div key={i} className="bg-card border border-border rounded-2xl overflow-hidden shadow-lg">
                      {/* Ticket Header */}
                      <div className="bg-secondary/40 px-6 py-4 border-b border-border flex justify-between items-center flex-wrap gap-4">
                        <div className="flex items-center space-x-3">
                          <span className="px-2 py-1 bg-blue-600 text-white rounded text-xs font-bold tracking-widest uppercase">{story.id || `STORY-${i+1}`}</span>
                          <h3 className="text-xl font-bold text-foreground">{story.title}</h3>
                        </div>
                        <div className="flex items-center space-x-2">
                          <span className={`px-2 py-1 rounded text-xs font-bold uppercase ${story.priority === 'Highest' ? 'bg-red-500/20 text-red-500' : 'bg-primary/20 text-primary'}`}>P: {story.priority}</span>
                          <span className="px-2 py-1 bg-secondary border border-border rounded text-xs font-bold">{story.story_points} SP</span>
                        </div>
                      </div>
                      
                      <div className="p-6 grid lg:grid-cols-3 gap-8">
                        {/* Left Col: Context & AC */}
                        <div className="lg:col-span-2 space-y-8">
                          <div>
                            <h4 className="text-xs font-bold uppercase text-muted-foreground mb-2">Technical Description</h4>
                            <p className="text-sm">{story.technical_description}</p>
                          </div>
                          
                          <div>
                            <h4 className="text-xs font-bold uppercase text-primary mb-3 flex items-center"><CheckCircle className="w-4 h-4 mr-2"/> Acceptance Criteria</h4>
                            <div className="space-y-3">
                              {story.acceptance_criteria?.map((ac: string, k: number) => (
                                <div key={k} className="bg-secondary/20 p-3 rounded-lg font-mono text-xs border border-border text-foreground">
                                  {ac}
                                </div>
                              ))}
                            </div>
                          </div>

                          {/* Engineering Tasks */}
                          <div className="grid md:grid-cols-2 gap-6 pt-4 border-t border-border">
                            <div>
                              <h4 className="text-xs font-bold uppercase text-blue-500 mb-2">Backend Tasks</h4>
                              <ul className="text-xs space-y-2">{story.backend_tasks?.map((t: string, k: number) => <li key={k} className="flex"><div className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1 mr-2 shrink-0"/>{t}</li>)}</ul>
                            </div>
                            <div>
                              <h4 className="text-xs font-bold uppercase text-pink-500 mb-2">Frontend Tasks</h4>
                              <ul className="text-xs space-y-2">{story.frontend_tasks?.map((t: string, k: number) => <li key={k} className="flex"><div className="w-1.5 h-1.5 rounded-full bg-pink-500 mt-1 mr-2 shrink-0"/>{t}</li>)}</ul>
                            </div>
                          </div>
                        </div>

                        {/* Right Col: Metadata & QA */}
                        <div className="space-y-6">
                          <div className="bg-secondary/30 p-4 rounded-xl border border-border">
                            <h4 className="text-xs font-bold uppercase text-muted-foreground mb-3 flex items-center"><ListChecks className="w-4 h-4 mr-2"/> QA Scenarios</h4>
                            <ul className="space-y-2 text-xs">
                              {story.qa_tasks?.map((qa: string, k: number) => <li key={k} className="border-b border-border/50 pb-2">{qa}</li>)}
                            </ul>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* RISKS & COMPLEXITY TAB */}
          {activeTab === "Risks & Complexity" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-2xl font-bold flex items-center"><AlertTriangle className="mr-3 text-orange-500 w-6 h-6"/> Technical Risks & Mitigations</h2>
              
              {!delivery?.risks_analysis || delivery.risks_analysis.length === 0 ? <p className="text-muted-foreground">No risks identified.</p> : (
                <div className="space-y-4">
                  {delivery.risks_analysis.map((risk: any, i: number) => (
                    <div key={i} className="bg-card border border-border p-6 rounded-xl relative overflow-hidden">
                      <div className="absolute top-0 left-0 w-1 h-full bg-orange-500"/>
                      <div className="flex justify-between items-start mb-2">
                        <h3 className="font-bold text-lg">{risk.name}</h3>
                        <span className={`px-2 py-1 rounded text-xs font-bold ${risk.confidence_score < 0.6 ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>Confidence: {(risk.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                      <p className="text-muted-foreground text-sm mb-4">{risk.reasoning_notes}</p>
                      <div className="bg-orange-500/10 border border-orange-500/20 p-4 rounded-lg">
                        <h4 className="text-xs uppercase text-orange-500 font-bold mb-1">Mitigation Strategy</h4>
                        <p className="text-sm text-orange-300">{risk.mitigation_strategy}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* OBSERVABILITY TAB */}
          {activeTab === "Observability" && (
            <div className="space-y-8 animate-in fade-in">
              <h2 className="text-2xl font-bold flex items-center"><Info className="mr-3 text-blue-500 w-6 h-6"/> Pipeline Telemetry</h2>
              
              <div className="grid md:grid-cols-3 gap-6 mb-8">
                <div className="bg-card border border-border p-6 rounded-xl text-center">
                  <Activity className="w-8 h-8 text-blue-500 mx-auto mb-2"/>
                  <p className="text-sm text-muted-foreground">Total API Calls</p>
                  <p className="text-2xl font-extrabold">{observability?.total_gemini_calls || 0}</p>
                </div>
                <div className="bg-card border border-border p-6 rounded-xl text-center">
                  <Cpu className="w-8 h-8 text-purple-500 mx-auto mb-2"/>
                  <p className="text-sm text-muted-foreground">Tokens Used</p>
                  <p className="text-2xl font-extrabold">{observability?.total_tokens_used?.toLocaleString() || 0}</p>
                </div>
                <div className="bg-card border border-border p-6 rounded-xl text-center">
                  <Target className="w-8 h-8 text-green-500 mx-auto mb-2"/>
                  <p className="text-sm text-muted-foreground">Est. Cost</p>
                  <p className="text-2xl font-extrabold">${(observability?.estimated_cost_usd || 0).toFixed(4)}</p>
                </div>
              </div>

              <div className="bg-card border border-border rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-secondary/50 text-muted-foreground uppercase">
                    <tr>
                      <th className="px-6 py-3">Stage</th>
                      <th className="px-6 py-3">Latency (s)</th>
                      <th className="px-6 py-3">Tokens</th>
                      <th className="px-6 py-3">Model</th>
                    </tr>
                  </thead>
                  <tbody>
                    {observability?.logs?.map((log: any, i: number) => (
                      <tr key={i} className="border-b border-border/50">
                        <td className="px-6 py-4 font-semibold text-foreground">{log.stage}</td>
                        <td className="px-6 py-4">{log.latency_seconds}</td>
                        <td className="px-6 py-4">{log.token_estimate}</td>
                        <td className="px-6 py-4 text-xs font-mono">{log.model}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}
