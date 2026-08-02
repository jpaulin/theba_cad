
import pygame, random, math

#
#
# Swarm of guests in a almost empty house

pygame.init()
font = pygame.font.SysFont("arial", 16)

W,H=1000,700
CELL=10
GW,GH=W//CELL,H//CELL
screen=pygame.display.set_mode((W,H))
clock=pygame.time.Clock()
pygame.display.set_caption("Thebad Comfy 0.2")

# Ongelmakartta
problem_map = [[0.0]*GW for _ in range(GH)]

# Seinät
wall=[[0]*GW for _ in range(GH)]

#
comfort=[[0]*GW for _ in range(GH)]
pressure=[[0.0]*GW for _ in range(GH)]

for y in range(GH):
    for x in range(GW):
        comfort[y][x]=0.5+0.5*math.sin(x*0.09)*math.cos(y*0.07)

def plannerAddRoomRect():
    global wall

    for x in range(GW):
        wall[0][x]=wall[-1][x]=1
    for y in range(GH):
        wall[y][0]=wall[y][-1]=1
    for y in range(8,GH-8):
        wall[y][GW//2]=1
    for y in range(GH//2-3,GH//2+4):
        wall[y][GW//2]=0    

plannerAddRoomRect()

# for x in range(GW):
#     wall[0][x]=wall[-1][x]=1
# for y in range(GH):
#     wall[y][0]=wall[y][-1]=1
# for y in range(8,GH-8):
#     wall[y][GW//2]=1
# for y in range(GH//2-3,GH//2+4):
#     wall[y][GW//2]=0

EXIT=(GW-2,GH//2)

class Agent:
    def __init__(self):
        while True:
            self.x=random.uniform(3,GW-3)
            self.y=random.uniform(3,GH-3)
            if not wall[int(self.y)][int(self.x)]: break
        self.vx=self.vy=0
        # nukkumistarve, "lepo"
        self.maxspeed=random.uniform(1.0,2.2)
        self.explore=random.uniform(.4,1)
        self.privacy=random.uniform(.2,.8)
        self.social=random.uniform(.2,.8)
        self.comfy=random.uniform(.4,1)
        self.exit=random.uniform(0,.2)
        self.heading=random.random()*6.28
        self.lastBlurt="" # my blurt
        self.last_blurt = pygame.time.get_ticks() # initialize a timestamp
        self.blurt_until = 0

    # Agents are talking. 
    def update_blurt(self):
        now = pygame.time.get_ticks()

        if now - self.last_blurt < 30000:
            return

        self.last_blurt = now

        thoughts = []

        if comfort[int(self.y)][int(self.x)] > 0.75:
            thoughts.append("Feels cozy.")

        if pressure[int(self.y)][int(self.x)] > 80:
            thoughts.append("Too crowded.")

        if abs(self.x - EXIT[0]) < 5:
            thoughts.append("Exit nearby.")

        if self.social > self.privacy:
            thoughts.append("Where is everyone?")

        if self.privacy > self.social:
            thoughts.append("Need some privacy.")

        if self.vx*self.vx + self.vy*self.vy < 0.01:
            thoughts.append("Not sure...")

        if not thoughts:
            thoughts = [
                "Exploring.",
                "Nice room.",
                "Looking around.",
                "Interesting...",
                "Walking."
            ]

        self.blurt = random.choice(thoughts)

        self.blurt_until = now + 3500



    def sample(self,x,y):
        x=max(1,min(GW-2,int(x))); y=max(1,min(GH-2,int(y)))
        return comfort[y][x],pressure[y][x]

    def update(self,agents):
        fx=fy=0
        # comfort gradient
        c0,p0=self.sample(self.x,self.y)
        eps=1
        cx1,_=self.sample(self.x+eps,self.y)
        cx2,_=self.sample(self.x-eps,self.y)
        cy1,_=self.sample(self.x,self.y+eps)
        cy2,_=self.sample(self.x,self.y-eps)
        fx+=(cx1-cx2)*self.comfy*2
        fy+=(cy1-cy2)*self.comfy*2
        # pressure
        _,px1=self.sample(self.x+1,self.y)
        _,px2=self.sample(self.x-1,self.y)
        _,py1=self.sample(self.x,self.y+1)
        _,py2=self.sample(self.x,self.y-1)
        fx+=(px1-px2)*0.02
        fy+=(py1-py2)*0.02
        # exit
        dx=EXIT[0]-self.x; dy=EXIT[1]-self.y
        d=max(1,math.hypot(dx,dy))
        fx+=dx/d*self.exit
        fy+=dy/d*self.exit
        # explore wander
        self.heading+=random.uniform(-0.15,0.15)
        fx+=math.cos(self.heading)*0.08*self.explore
        fy+=math.sin(self.heading)*0.08*self.explore
        # social/privacy
        for a in agents:
            if a is self: continue
            dx=self.x-a.x; dy=self.y-a.y
            d=max(.01,math.hypot(dx,dy))
            ux,uy=dx/d,dy/d
            if d<4:
                fx+=ux*self.privacy*0.3
                fy+=uy*self.privacy*0.3
            elif d>8:
                fx-=ux*self.social*0.03
                fy-=uy*self.social*0.03
        # wall repel
        gx,gy=int(self.x),int(self.y)
        for yy in range(max(0,gy-2),min(GH,gy+3)):
            for xx in range(max(0,gx-2),min(GW,gx+3)):
                if wall[yy][xx]:
                    dx=self.x-xx; dy=self.y-yy
                    d=max(.2,math.hypot(dx,dy))
                    if d<2.5:
                        fx+=(dx/d)*(2.5-d)*0.25
                        fy+=(dy/d)*(2.5-d)*0.25
        self.vx=(self.vx+fx)*0.92
        self.vy=(self.vy+fy)*0.92
        s=math.hypot(self.vx,self.vy)
        if s>self.maxspeed:
            self.vx*=self.maxspeed/s; self.vy*=self.maxspeed/s
        nx=self.x+self.vx*0.15
        ny=self.y+self.vy*0.15
        if not wall[int(ny)][int(nx)]:
            self.x,self.y=nx,ny
        else:
            self.vx*=-0.3; self.vy*=-0.3

agents=[Agent() for _ in range(10)]

running=True
while running:
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        if pygame.mouse.get_pressed()[0]:
            mx,my=pygame.mouse.get_pos(); x=mx//CELL; y=my//CELL
            if 0<x<GW-1 and 0<y<GH-1: wall[y][x]=1
        if pygame.mouse.get_pressed()[2]:
            mx,my=pygame.mouse.get_pos(); x=mx//CELL; y=my//CELL
            if 0<x<GW-1 and 0<y<GH-1: wall[y][x]=0
        if e.type==pygame.KEYDOWN and e.key==pygame.K_SPACE:
            mx,my=pygame.mouse.get_pos(); cx,cy=mx//CELL,my//CELL
            for yy in range(max(1,cy-4),min(GH-1,cy+5)):
                for xx in range(max(1,cx-4),min(GW-1,cx+5)):
                    if not wall[yy][xx]:
                        pressure[yy][xx]+=400
    new=[row[:] for row in pressure]
    for y in range(1,GH-1):
        for x in range(1,GW-1):
            if wall[y][x]: continue
            s=pressure[y][x]*0.6
            n=0
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if not wall[y+dy][x+dx]:
                    s+=pressure[y+dy][x+dx]*0.1; n+=1
            new[y][x]=s*0.995
    pressure=new
    for a in agents: 
        a.update(agents)
        a.update_blurt()
    screen.fill((25,25,28))
    for y in range(GH):
        for x in range(GW):
            r=pygame.Rect(x*CELL,y*CELL,CELL,CELL)
            if wall[y][x]:
                pygame.draw.rect(screen,(30,30,30),r)
            else:
                c=int(max(0,min(255,comfort[y][x]*140+pressure[y][x]*0.15)))
                pygame.draw.rect(screen,(40,c,90),r)
    pygame.draw.circle(screen,(255,60,60),(EXIT[0]*CELL+5,EXIT[1]*CELL+5),5)
    for a in agents:
        pygame.draw.circle(screen,(250,250,250),(int(a.x*CELL),int(a.y*CELL)),4)
        pygame.draw.line(screen,(255,255,0),(int(a.x*CELL),int(a.y*CELL)),
                         (int((a.x+a.vx*2)*CELL),int((a.y+a.vy*2)*CELL)),1)
        now = pygame.time.get_ticks()
        if now < a.blurt_until:
            text = font.render(a.blurt, True, (255,255,210))
            pad = 3
            box = text.get_rect()

            box.x = int(a.x*CELL) + 8
            box.y = int(a.y*CELL) - 22

            pygame.draw.rect(screen,(40,40,40),box.inflate(6,6),border_radius=5)
            pygame.draw.rect(screen,(220,220,220),box.inflate(6,6),1,border_radius=5)

            screen.blit(text,box)
    pygame.display.flip()
    clock.tick(60)
pygame.quit()
