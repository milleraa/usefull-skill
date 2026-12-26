// Negative tools for vertical through-bores. Subtract at the bottom face.
// h = thickness, contact_d = free diameter between tips (not shaft diameter).
// Entry chamfer at +Z. Dimensions in mm. No external dependencies.
module fdm_pin_bore(h, contact_d, relief, width, count, tilt, lead) {
    e = 0.02;
    r = contact_d/2;
    R = r + relief;
    t = width/2;
    a = r + t;
    assert(h > lead && lead >= 0 && r > 0 && width > 0 && relief > width);
    assert(count >= 3 && floor(count)==count && tilt >= 0 && tilt < 90);
    // Keep each rounded rib inside its own angular sector, including the root.
    spread = tilt - asin(a*sin(tilt)/(R+t));
    assert(spread + 2*asin(t/a) < 360/count, "Too many or too steep fins");
    $fn = 96;
    union() {
        translate([0,0,-e]) linear_extrude(h + 2*e) difference() {
            circle(r=R);
            for (i=[0:count-1]) rotate(i*360/count) translate([a,0])
                rotate(tilt) hull() {
                    circle(r=t);
                    translate([R+t,0]) circle(r=t);
                }
        }
        if (lead > 0) translate([0,0,h-lead])
            cylinder(h=lead+2*e, r1=r, r2=r+lead+2*e);
    }
}

// Short radial lands: local contact, not a spring.
module fdm_ribbed_bore(h, contact_d, relief=1.2, width=1, count=3, lead=0.6) {
    fdm_pin_bore(h, contact_d, relief, width, count, 0, lead);
}

// Slanted fins: leave solid material OUTSIDE the relief diameter.
module fdm_fin_bore(h, contact_d, relief=4, width=1, count=6, tilt=60, lead=0.6) {
    assert(tilt > 0);
    fdm_pin_bore(h, contact_d, relief, width, count, tilt, lead);
}
