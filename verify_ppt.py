from pptx import Presentation
prs = Presentation(r'C:\Users\dante\.openclaw\workspace\AI技术产业调研_2026.pptx')
print(f'Slides: {len(prs.slides)}')
for i, slide in enumerate(prs.slides):
    texts = []
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text.strip():
            t = shape.text[:60].replace('\n', ' ').replace('\r', '')
            texts.append(t)
    first = texts[0] if texts else '(empty)'
    print(f'Slide {i+1}: {first}')
