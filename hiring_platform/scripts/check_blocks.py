from pathlib import Path
p=Path('hiring_platform/app/templates/hr/dashboard.html')
s=p.read_text(encoding='utf-8')
print('block count:', s.count('{% block'))
print('endblock count:', s.count('{% endblock %}'))
print('extends count:', s.count('{% extends'))
lines=s.splitlines()
print('--- tail lines ---')
for i in range(max(0,len(lines)-30), len(lines)):
    print(i+1, lines[i])
print('--- endblock locations ---')
for idx, line in enumerate(lines, start=1):
    if '{% endblock' in line:
        print(idx, line)
print('--- block locations ---')
for idx, line in enumerate(lines, start=1):
    if '{% block' in line:
        print(idx, line)
