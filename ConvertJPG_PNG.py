from PIL import Image

img = Image.open("jukebox.jpg")  # Replace with your JPG filename
img.save("jukebox_bg.png", "PNG")