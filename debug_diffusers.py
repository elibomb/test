"""Debug what diffusers returns."""
import torch
from diffusers import DiffusionPipeline
import numpy as np

# Load model
pipe = DiffusionPipeline.from_pretrained(
    'damo-vilab/text-to-video-ms-1.7b',
    torch_dtype=torch.float32
)

# Generate just 1 step to check output
print('Running inference with 1 step...')
result = pipe(
    prompt='test',
    num_frames=2,
    num_inference_steps=1,
)

print(f'Type of result: {type(result)}')
print(f'Result attributes: {[a for a in dir(result) if not a.startswith("_")]}')
print(f'Type of result.frames: {type(result.frames)}')
print(f'Len of result.frames: {len(result.frames)}')
print(f'Type of result.frames[0]: {type(result.frames[0])}')
print(f'Len of result.frames[0]: {len(result.frames[0])}')
print(f'Type of result.frames[0][0]: {type(result.frames[0][0])}')

first_frame = result.frames[0][0]
print(f'First frame type: {type(first_frame)}')
print(f'Has size attr: {hasattr(first_frame, "size")}')
if hasattr(first_frame, 'size'):
    print(f'First frame.size: {first_frame.size}')
    print(f'First frame.size type: {type(first_frame.size)}')

# Check if it's numpy array
if isinstance(first_frame, np.ndarray):
    print(f'First frame is numpy array with shape: {first_frame.shape}')
else:
    print(f'First frame is NOT numpy array')

# Check the structure more
print(f'\nFull structure inspection:')
print(f'result.frames is a list with {len(result.frames)} items')
print(f'result.frames[0] is a {type(result.frames[0])}')
print(f'If list, has {len(result.frames[0])} items')
first = result.frames[0][0]
print(f'first is type: {type(first)}')
