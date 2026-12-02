// Dimensions in mm. The pad is horizontal; +X points toward the arena.
// Put the original pen tail at (0,0,20). Local x points along the pen.
// Local export "sleeve" has its physical pen-tail datum at the origin.
part="dock"; // [dock,sleeve,gate,assembly,ref_sleeve,ref_gate,ref_open_gate,ref_pen,ref_hardware]
angle=30;    // [30,40]
pen_bore=5.35; // nominal for an actual 5.00 mm barrel, verify before bonding
insert_depth=22;
$fn=56;
tail_height=20;
pivot_x=-11.5; pivot_y=-10.9; pivot_z=-0.75;
module box(x0,x1,y0,y1,z0,z1){translate([x0,y0,z0])cube([x1-x0,y1-y0,z1-z0]);}
module pin(x,y,z0,z1,d,n=$fn){translate([x,y,z0])cylinder(h=z1-z0,d=d,$fn=n);}
module afhex(x,y,z0,z1,af){pin(x,y,z0,z1,af/cos(30),6);}
module axial(x0,x1,r0,r1){translate([x0,0,0])rotate([0,90,0])cylinder(h=x1-x0,r1=r0,r2=r1);}
module yzprism(x0,x1,pts){
  translate([x0,0,0])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])linear_extrude(x1-x0)polygon(pts);
}
module pen_frame(){translate([0,0,tail_height])rotate([0,angle,0])children();}
module pivot_frame(){translate([pivot_x,pivot_y,pivot_z])children();}
module sleeve(){
  // Long flat-sided sleeve, shallow lead-in, through vent, witness window.
  difference(){
    union(){
      yzprism(-2.8,insert_depth,[[-4.1,-2.9],[-2.9,-4.1],[2.9,-4.1],[4.1,-2.9],[4.1,2.9],[2.9,4.1],[-2.9,4.1],[-4.1,2.9]]);
      box(-15,-2.2,-3.4,3.4,-3.45,-0.75); // solid rear hold-down tongue
      box(1,3.6,-7.8,-3.6,-2.8,0.9); // off-centre indexing lug
    }
    axial(0,insert_depth+0.02,pen_bore/2,pen_bore/2);
    axial(insert_depth-0.8,insert_depth+0.03,pen_bore/2,pen_bore/2+0.48);
    // Outlets for air/excess adhesive and an unobstructed seating witness.
    pin(1.6,0,1.85,4.25,1.75); pin(11.2,0,1.9,4.25,1.75);
    translate([-.08,0,0])rotate([0,-90,0])cylinder(h=3,d=1.35);
    axial(-0.18,.15,0.68,0.68);
  }
}
module gate(){
  difference(){
    union(){
      cylinder(h=3.25,d=13.5);
      hull(){pin(0,3,0,3.25,5.0);pin(0,12.6,0,3.25,5.0);}
      hull(){pin(0,-2,0,3.25,5);pin(0,-7.6,0,3.25,5.5);}
    }
    pin(0,0,-.1,3.4,3.45);
    for(i=[0:5:85])hull(){
      pin(4.40*cos(i),-4.40*sin(i),-.15,3.4,2.60,30);
      pin(4.40*cos(i+5),-4.40*sin(i+5),-.15,3.4,2.60,30);
    }
  }
}
module gate_at(open=false){pivot_frame()rotate([0,0,open?90:0])gate();}
module cradle(){
  difference(){
    union(){
      // Rear tongue is captured above by the keeper when front-heavy.
      box(-15.6,-2.9,-5.35,5.35,-6.55,-3.77);
      for(yr=[[-5.35,-3.63],[3.63,5.35]])box(-15.6,-3.25,yr[0],yr[1],-5.1,-1.8);
      box(-3.05,14,-5.5,5.5,-6.55,-4.40);
      box(11.2,14,-5.5,5.5,-6.5,-4.1);
      for(yr=[[-5.7,-4.3],[4.3,5.7]])box(-3,14,yr[0],yr[1],-5.8,-.15);
      // Two sides of this recess retain the lug axially; the downslope face
      // locates the key at local x3.6. The lug is asymmetrical to clock it.
      box(-3.1,8.4,-9.55,-4.25,-6.3,-3.05);
      box(-3.1,.57,-9.55,-4.25,-5.8,0.2);
      box(3.6,8.4,-9.55,-4.25,-5.8,0.2);
      // Pivot support. 3.25 mm keeper, washer, M3x14, DIN985 in bottom pocket.
      pin(pivot_x,pivot_y,-9.3,pivot_z,13.7);
      box(-14.8,-7.2,pivot_y,-4.9,-8.1,-4.85);
    }
    box(.57,3.60,-9.7,-4.20,-3.05,1.2);
    pin(pivot_x,pivot_y,-9.4,pivot_z+.1,3.48);
    afhex(pivot_x,pivot_y,-9.4,-5.25,5.85);
  }
  pin(pivot_x+4.40,pivot_y,pivot_z-.04,pivot_z+2.2,2.2,36);
}
module wedge(){
  difference(){
    union(){
      hull(){for(x=[-6,13])for(y=[-12,12])pin(x,y,0,4,4);}
      for(y=[-3.20,3.20])hull(){
        box(-5.5,9.9,y-1.5,y+1.5,3.1,4.3);
        pen_frame()box(-14.3,-12.1,y-1.5,y+1.5,-6.55,-5.8);
        pen_frame()box(11.2,13.8,y-1.5,y+1.5,-6.55,-5.8);
      }
      pen_frame()cradle();
    }
    for(y=[-10,10]){
      pin(0,y,-.1,4.25,3.45);
      pin(0,y,4,42,6.45); // driver & socket head clearance
    }
    pin(-5,0,-.1,2.30,2.30);
    hull(){for(x=[7.65,8.35])pin(x,0,-.1,2.30,2.30);}
    // Remove the high corner of the horizontal foot under the 40-degree
    // sleeve nose. The bearing ends at local x=14 and remains intact.
    pen_frame()box(14.001,36,-4.65,4.65,-4.47,13);
    for(i=[1:(angle==30?3:4)])pin(2+i*2.25,10,3.42,4.18,1.20,24);
  }
}
module pivot_hardware(){
    // Visual only. Screw head and washer top, nylon-lock nut underside.
    difference(){pin(pivot_x,pivot_y,pivot_z+3.25,pivot_z+3.75,7);pin(pivot_x,pivot_y,pivot_z+3.23,pivot_z+3.77,3.2);}
    difference(){
       union(){pin(pivot_x,pivot_y,-11,pivot_z+3.78,3);pin(pivot_x,pivot_y,pivot_z+3.75,pivot_z+6.75,5.5);}
       afhex(pivot_x,pivot_y,pivot_z+5.2,pivot_z+6.85,2.5);
    }
    difference(){afhex(pivot_x,pivot_y,-9.25,-5.25,5.5);pin(pivot_x,pivot_y,-9.35,-5.15,3.02);}
}
if(part=="sleeve")sleeve();
if(part=="gate")gate();
if(part=="dock")wedge();
if(part=="ref_sleeve")pen_frame()sleeve();
if(part=="ref_gate")pen_frame()gate_at(false);
if(part=="ref_open_gate")pen_frame()gate_at(true);
if(part=="ref_hardware")pen_frame()pivot_hardware();
if(part=="ref_pen")pen_frame()axial(0,155,2.5,2.5);
if(part=="assembly"){
  color("#68988e")wedge();
  color("#f3af60")pen_frame()sleeve();
  color("#54839c")pen_frame()gate_at();
  color("silver")pen_frame()pivot_hardware();
  color("#43464a")pen_frame()axial(0,155,2.5,2.5);
}
