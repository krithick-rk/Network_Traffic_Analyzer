import httpx
import asyncio

async def main():
    async with httpx.AsyncClient() as client:
        with open('large.csv', 'wb') as f:
            f.write(b'duration,packet_count,byte_count,src_port,dst_port,protocol\n' * 50000)
        
        files = {'file': ('large.csv', open('large.csv', 'rb'), 'text/csv')}
        res = await client.post('http://localhost:8000/analyze-csv', files=files)
        print('Status:', res.status_code)
        print('Response:', res.text)

asyncio.run(main())
