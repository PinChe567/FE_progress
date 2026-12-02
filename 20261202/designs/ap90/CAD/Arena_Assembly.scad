// AP90 fixture assembly in mm. The AP90 work surface is at Z = 0.
// Set the bench side as seen from the arena opening, looking toward the ball.
down_angle = 40;        // [30,40]
stage_on_right = false; // false = left, true = right
use_riser = true;       // Optional height compensation only on 40-degree dock
gate_open = false;
show_pen = true;        // Short section of the user's pen, for orientation only
exploded = 0;           // Separation distance in mm (0 = assembled)
riser_h = 185*(sin(40)-sin(30));
angle_z = stage_on_right ? -90 : 90;
use_extra = use_riser && down_angle == 40;
pad = [22, stage_on_right ? -24 : 24, 12];
dock_z = use_extra ? riser_h + 2*exploded : exploded;
assert(down_angle==30 || down_angle==40);
module part_mesh(filename){import(str("../STL/",filename,".stl"),convexity=12);}
module pen_frame(){translate([0,0,20]) rotate([0,down_angle,0]) children();}
color("#6E9397") part_mesh(stage_on_right ? "AP90_Tail_Adapter_Right" : "AP90_Tail_Adapter");
translate(pad) rotate([0,0,angle_z]){
  if(use_extra) translate([0,0,exploded]) color("#CAD8D5") part_mesh("Riser_40");
  translate([0,0,dock_z]){
    color("#477C77") part_mesh(str("Tail_Dock_",down_angle));
    pen_frame(){
      translate([-11.5,-10.9,-0.75]) rotate([0,0,gate_open?90:0]) color("#486E99") part_mesh("Tail_Keeper");
      translate([0,0,exploded]){
        color("#DE9E58") part_mesh("Tail_Key");
        if(show_pen) color("#454C52") translate([0,0,0]) rotate([0,90,0]) cylinder(h=58,d=5,$fn=48);
      }
    }
  }
}

