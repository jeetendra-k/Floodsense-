"""Synthetic river-stage flood and evacuation model. GPL-3.0-or-later."""
from dataclasses import dataclass
import heapq
import math
from collections import defaultdict
import numpy as np

@dataclass
class FloodGrid:
    axis: np.ndarray
    elevation: np.ndarray
    river_level: np.ndarray
    activation: np.ndarray
    step: float
    def sample(self, xy, stage):
        ix = round((xy[0] - self.axis[0]) / self.step)
        iy = round((xy[1] - self.axis[0]) / self.step)
        if not 0 <= ix < len(self.axis) or not 0 <= iy < len(self.axis):
            return False, 0.
        return bool(self.activation[iy, ix] <= stage), float(self.river_level[iy] + stage)
    def depth(self, stage):
        return np.where(self.activation <= stage,
                        np.maximum(0, self.river_level[:, None] + stage - self.elevation), 0.)

def build_grid(axis, elevation, river_level, sources):
    """Minimax priority flood: minimum stage required to connect to the river."""
    delta = elevation - river_level[:, None]
    n=len(axis)
    activation=np.full((n,n), np.inf)
    queue=[]
    for y,x in zip(*np.nonzero(sources)):
        value=float(delta[y,x])
        activation[y,x]=value
        heapq.heappush(queue,(value,y,x))
    while queue:
        value,y,x=heapq.heappop(queue)
        if value != activation[y,x]: continue
        for dy,dx in [(0,-1),(0,1),(-1,0),(1,0)]:
            ny,nx=y+dy,x+dx
            if not 0<=ny<n or not 0<=nx<n: continue
            candidate=max(value,float(delta[ny,nx]))
            if candidate<activation[ny,nx]:
                activation[ny,nx]=candidate
                heapq.heappush(queue,(candidate,ny,nx))
    return FloodGrid(axis,elevation,river_level,activation,float(axis[1]-axis[0]))

def road_states(graph, grid, stage, height):
    result={}
    for edge,(a,b,kind) in enumerate(graph.edges):
        if kind=='country':continue
        p,q=graph.nodes[a],graph.nodes[b]
        length=math.dist(p,q)
        n=max(2,math.ceil(length/2.5)+1)
        depths=[]
        for t in np.linspace(0,1,n):
            xy=(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t)
            wet,level=grid.sample(xy,stage)
            depths.append(max(0.,level-height(*xy)-.05) if wet else 0.)
        depth=max(depths)
        result[edge]={'a':a,'b':b,'length':length,'depth':depth,
                      'closed':depth>=.25,'kind':kind}
    return result

def dijkstra(start, edges, occupancy, safe=True):
    adj=defaultdict(list)
    for i,e in edges.items():
        if safe and e['closed']:continue
        # Travel time proxy: slower on shallow water and under assigned demand.
        penalty=1+4*e['depth']+occupancy.get(i,0)/400 if safe else 1
        weight=e['length']*penalty
        adj[e['a']].append((e['b'],i,weight));adj[e['b']].append((e['a'],i,weight))
    dist={start:0.};previous={};heap=[(0.,start)]
    while heap:
        d,node=heapq.heappop(heap)
        if d!=dist[node]:continue
        for nxt,i,w in adj[node]:
            if d+w<dist.get(nxt,math.inf):
                dist[nxt]=d+w;previous[nxt]=(node,i);heapq.heappush(heap,(d+w,nxt))
    return dist,previous

def reconstruct(start,goal,previous):
    nodes=[goal];edges=[]
    while nodes[-1]!=start:
        prev,edge=previous[nodes[-1]]
        nodes.append(prev);edges.append(edge)
    return list(reversed(nodes)),list(reversed(edges))

def allocate(origins,shelters,edges,safe=True):
    capacities={s['node']:s['capacity'] for s in shelters}
    occupancy=defaultdict(int);allocations=[];unassigned={}
    # Process origins with few available shelters first, preventing simple
    # greedy demand from taking capacity away from isolated neighborhoods.
    options={}
    for source,pop in origins.items():
        dist,_=dijkstra(source,edges,{},safe)
        options[source]=sum(s['node'] in dist for s in shelters)
    for source,pop in sorted(origins.items(),key=lambda x:(options[x[0]],-x[1],x[0])):
        demand=pop
        while demand:
            dist,prev=dijkstra(source,edges,occupancy,safe)
            choices=[s for s in capacities if capacities[s]>0 and s in dist]
            if not choices:break
            destination=min(choices,key=lambda s:(dist[s],s))
            count=min(demand,capacities[destination])
            nodes,path=reconstruct(source,destination,prev)
            allocations.append({'origin':source,'shelter':destination,'people':count,
                                'nodes':nodes,'edges':path,
                                'length':sum(edges[i]['length'] for i in path)})
            demand-=count;capacities[destination]-=count
            for i in path:occupancy[i]+=count
        if demand:unassigned[source]=demand
    return allocations,dict(occupancy),unassigned

def evaluate_baseline(allocations,edges):
    return sum(a['people'] for a in allocations if not any(edges[i]['closed'] for i in a['edges']))

def place_refuges(origins, existing, edges, candidates, nodes, flow, max_hubs=3, capacity=300, capacity_by_node=None):
    """Greedy maximum-coverage placement for emergency assembly sites.

    Reserve existing allocations; select elevated refuge candidates with reachable unmet
    demand, then assign residual cohorts within the new site's capacity.
    """
    unmet=dict(origins)
    occupied={s['node'] for s in existing}
    hubs=[];allocations=[];new_flow=dict(flow)
    for _ in range(max_hubs):
        options=[]
        for candidate in candidates:
            if candidate in occupied or any(math.dist(nodes[candidate],nodes[h['node']])<60 for h in hubs):
                continue
            dist,prev=dijkstra(candidate,edges,new_flow,True)
            reachable=[s for s in unmet if unmet[s]>0 and s in dist]
            site_capacity=(capacity_by_node or {}).get(candidate,capacity)
            coverage=min(site_capacity,sum(unmet[s] for s in reachable))
            if coverage:
                weighted=sum(unmet[s]*dist[s] for s in reachable)/sum(unmet[s] for s in reachable)
                options.append((coverage,-weighted,-candidate,candidate,dist,prev,reachable,site_capacity))
        if not options:break
        score,_,_,candidate,dist,prev,reachable,site_capacity=max(options,key=lambda item:item[:3])
        remaining=site_capacity
        for source in sorted(reachable,key=lambda s:(dist[s],s)):
            count=min(remaining,unmet[source])
            if not count:continue
            path_nodes,path_edges=reconstruct(candidate,source,prev)
            allocations.append({'origin':source,'shelter':candidate,'people':count,
              'nodes':list(reversed(path_nodes)),'edges':list(reversed(path_edges)),
              'length':sum(edges[i]['length'] for i in path_edges),'temporary':True})
            for i in path_edges:new_flow[i]=new_flow.get(i,0)+count
            unmet[source]-=count;remaining-=count
            if not remaining:break
        hubs.append({'node':candidate,'capacity':site_capacity,'assigned':site_capacity-remaining,'temporary':True})
    return hubs,allocations,new_flow,{k:v for k,v in unmet.items() if v}
