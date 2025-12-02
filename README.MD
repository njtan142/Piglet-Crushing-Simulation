Simulate piglet and sow in a pigpen. The pigs are shown as ovals with different colors indicating their type(for sow they have states; lying, sitting, standing), also display their collission rects in green. 

The pigs move in random direction. when their collission rects overlap, show indicator that there is possible piglet crushing event. 

Piglet crushing event only happens when the piglet and sow are overlapping then the sow changes its state from standing to sitting/lying or from sitting to lying. 

Code language is python, pygame library for rendering. the simulation has play, pause controls, simulation speed as well. I can click on the pig to change their parameters like entity size and collission rect size.

At the bottom, there is a metric displaying the number of piglet crushing events. And at which point in time it happened.