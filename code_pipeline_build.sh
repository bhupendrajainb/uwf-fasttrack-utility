#!/bin/sh

echo install stage started
aws --version
npm install
pip install --target ./layers/packages/python -r ./layers/packages/requirements.txt
echo install stage completed
echo deploying application
serverless deploy -s ${STAGE} -r $REGION --param="key=${DEPLOYMENT_ENV}" --verbose
if [ $? -ne 0 ]; then
  echo 'Build Failed'
  exit 1
else
  echo application deployed
fi
